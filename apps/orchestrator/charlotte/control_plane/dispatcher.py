from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.arbitration.project_director import ProjectDirectorArbitrationService
from charlotte.agents.registry import AgentRegistry
from charlotte.artifacts.contracts import artifact_spec_by_key
from charlotte.artifacts.final_report import FinalReportService
from charlotte.artifacts.manager import ArtifactManager
from charlotte.artifacts.repositories import ArtifactRepository, ArtifactVersionRepository
from charlotte.artifacts.revisions import ArtifactRevisionService
from charlotte.artifacts.review import ArtifactReviewService
from charlotte.config.settings import Settings, get_settings
from charlotte.context.broker import ContextBroker
from charlotte.context.compressor import ContextCompressor
from charlotte.control_plane.actions import is_action_executable
from charlotte.control_plane.decisions import build_decision_payload, decision_type_for_goal
from charlotte.discussions.manager import DiscussionManager
from charlotte.control_plane.work_sessions import build_rollup_report, finalize_work_session, summarize_work_session
from charlotte.goals.engine import GoalEngine
from charlotte.llm.model_router import ModelRouter
from charlotte.llm.openrouter import OpenRouterClient
from charlotte.metrics.collector import MetricsCollector
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    Decision,
    DecisionStatus,
    EventType,
    ArtifactStatus,
    Goal,
    GoalStatus,
    Run,
    ToolCall,
    ToolCallStatus,
    WorkflowAction,
    WorkflowActionStatus,
    WorkflowActionType,
    WorkSession,
    WorkSessionStatus,
)
from charlotte.persistence.repositories import (
    DecisionRepository,
    GoalRepository,
    ToolCallRepository,
    WorkflowActionRepository,
    WorkSessionRepository,
)
from charlotte.review.supervisor import ReviewSupervisorService
from charlotte.second_brain.store import SecondBrainStore
from charlotte.second_brain.update_pipeline import SecondBrainUpdateService
from charlotte.sandbox.capabilities import CapabilityPolicy
from charlotte.sandbox.manager import SandboxManager
from charlotte.tools.executor import ToolExecutor
from charlotte.tools.registry import build_default_registry
from charlotte.tools.tool_context import ToolContext
from charlotte.validation.finalization import RunFinalizationService
from charlotte.validation.manager import ValidationManager
from charlotte.work_sessions.domain_sessions import DomainSessionService


def now_utc() -> datetime:
    return datetime.now(UTC)


class ActionDispatcher:
    def __init__(
        self,
        *,
        session: Session,
        event_store: EventStore,
        goal_engine: GoalEngine,
        settings: Settings | None = None,
        registry: AgentRegistry | None = None,
        model_router: ModelRouter | None = None,
        context_broker: ContextBroker | None = None,
        goal_repository: GoalRepository | None = None,
        workflow_action_repository: WorkflowActionRepository | None = None,
        work_session_repository: WorkSessionRepository | None = None,
        decision_repository: DecisionRepository | None = None,
        tool_call_repository: ToolCallRepository | None = None,
    ) -> None:
        self.session = session
        self.event_store = event_store
        self.goal_engine = goal_engine
        self.settings = settings or get_settings()
        self.goal_repository = goal_repository or GoalRepository(session)
        self.workflow_action_repository = workflow_action_repository or WorkflowActionRepository(session)
        self.work_session_repository = work_session_repository or WorkSessionRepository(session)
        self.decision_repository = decision_repository or DecisionRepository(session)
        self.tool_call_repository = tool_call_repository or ToolCallRepository(session)
        self.registry = registry or AgentRegistry(session=session, settings=self.settings, event_store=event_store)
        if not self.registry.all():
            self.registry.load()
        self.registry.sync_to_database()
        self.context_broker = context_broker or ContextBroker(
            session,
            event_store,
            SecondBrainStore(self.settings.second_brain_path),
        )
        self.model_router = model_router or ModelRouter(
            session=session,
            settings=self.settings,
            event_store=event_store,
            client=OpenRouterClient(self.settings),
        )
        self.artifact_manager = ArtifactManager(
            session=session,
            event_store=event_store,
            context_broker=self.context_broker,
        )
        self.artifact_repository = ArtifactRepository(session)
        self.artifact_version_repository = ArtifactVersionRepository(session)
        self.artifact_review_service = ArtifactReviewService(
            session=session,
            event_store=event_store,
            context_broker=self.context_broker,
            model_router=self.model_router,
            repo_root=self.settings.repo_root,
        )
        self.review_supervisor_service = ReviewSupervisorService(
            session=session,
            event_store=event_store,
            context_broker=self.context_broker,
            model_router=self.model_router,
            goal_engine=self.goal_engine,
            repo_root=self.settings.repo_root,
        )
        self.discussion_manager = DiscussionManager(
            session=session,
            event_store=event_store,
            context_broker=self.context_broker,
            model_router=self.model_router,
            repo_root=self.settings.repo_root,
        )
        self.arbitration_service = ProjectDirectorArbitrationService(
            session=session,
            event_store=event_store,
            context_broker=self.context_broker,
            model_router=self.model_router,
            goal_engine=self.goal_engine,
            repo_root=self.settings.repo_root,
        )
        self.artifact_revision_service = ArtifactRevisionService(
            session=session,
            event_store=event_store,
            context_broker=self.context_broker,
            goal_engine=self.goal_engine,
            artifact_manager=self.artifact_manager,
        )
        self.domain_sessions = DomainSessionService(
            session=session,
            settings=self.settings,
            event_store=event_store,
            registry=self.registry,
            model_router=self.model_router,
            context_builder=self.context_broker.builder,
        )
        self.context_compressor = ContextCompressor(
            session=session,
            event_store=event_store,
            store=self.context_broker.second_brain,
        )
        self.second_brain_update_service = SecondBrainUpdateService(
            session=session,
            event_store=event_store,
            store=self.context_broker.second_brain,
        )
        self.validation_manager = ValidationManager(session)
        self.run_finalization_service = RunFinalizationService(
            session=session,
            event_store=event_store,
            validation_manager=self.validation_manager,
            final_report_service=FinalReportService(
                session=session,
                event_store=event_store,
                artifact_manager=self.artifact_manager,
            ),
        )
        self.sandbox_manager = SandboxManager(self.settings)
        self.tool_executor = ToolExecutor(
            build_default_registry(),
            policy=CapabilityPolicy(self.settings.capabilities_config),
        )

    def dispatch_next(self, run_id: str) -> WorkflowAction | None:
        action = self.workflow_action_repository.first_pending(run_id)
        if action is None:
            return None
        self.dispatch_action(action.id)
        return action

    def dispatch_action(self, action_id: str) -> WorkflowAction:
        action = self.workflow_action_repository.get_required(action_id)
        if action.status in {
            WorkflowActionStatus.COMPLETED,
            WorkflowActionStatus.FAILED,
            WorkflowActionStatus.CANCELLED,
            WorkflowActionStatus.SKIPPED,
        }:
            return action

        if not is_action_executable(action.action_type):
            self._fail_action(action, reason="unsupported_action_type")
            return action

        action.status = WorkflowActionStatus.RUNNING
        action.started_at = action.started_at or now_utc()
        self.event_store.append_event(
            run_id=action.run_id,
            source_type="workflow_action",
            source_id=action.id,
            event_type=EventType.WORKFLOW_ACTION_STARTED,
            summary=f"Workflow action {action.action_type.value} started.",
            payload={"workflow_action_id": action.id, "action_type": action.action_type.value},
        )

        tool_call = self._start_tool_call(action)
        try:
            if action.action_type == WorkflowActionType.WORK_SESSION:
                output_payload = self._execute_work_session(action)
                self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.ARTIFACT_GENERATION:
                output_payload = self._execute_artifact_generation(action)
                if output_payload.get("skipped"):
                    self._skip_action(action, output_payload=output_payload)
                else:
                    self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.REVIEW_TASK:
                output_payload = self._execute_review_task(action)
                self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.CROSS_TEAM_DISCUSSION:
                output_payload = self._execute_cross_team_discussion(action)
                self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.DECISION_ARBITRATION:
                output_payload = self._execute_decision_arbitration(action)
                self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.ARTIFACT_REVISION:
                output_payload = self._execute_artifact_revision(action)
                if output_payload.get("skipped"):
                    self._skip_action(action, output_payload=output_payload)
                else:
                    self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.RUN_FINALIZATION:
                output_payload = self._execute_run_finalization(action)
                self._complete_action(action, output_payload=output_payload)
                if output_payload.get("status") == "finalized":
                    metrics_result = MetricsCollector(self.session, event_store=self.event_store).materialize_run_snapshot(
                        action.run_id,
                        generated_by="run_finalization.completed",
                        emit_events=True,
                    )
                    export_refs = output_payload.setdefault("export_refs", {})
                    if isinstance(export_refs, dict):
                        export_refs["metrics_snapshot"] = f"/runs/{action.run_id}/metrics/snapshots/{metrics_result.snapshot.id}"
                    action.output_payload = output_payload
            elif action.action_type == WorkflowActionType.CONTEXT_COMPRESSION:
                output_payload = self._execute_context_compression(action)
                if output_payload.get("status") == "skipped":
                    self._skip_action(action, output_payload=output_payload)
                else:
                    self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.SECOND_BRAIN_UPDATE:
                output_payload = self._execute_second_brain_update(action)
                if output_payload.get("status") == "skipped":
                    self._skip_action(action, output_payload=output_payload)
                else:
                    self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.REPO_EXPLORATION:
                output_payload = self._execute_repo_exploration(action, parent_tool_call_id=tool_call.id)
                self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.PROTOTYPE_TASK:
                output_payload = self._execute_prototype_task(action, parent_tool_call_id=tool_call.id)
                self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.RESEARCH_TASK:
                output_payload = self._execute_research_task(action, parent_tool_call_id=tool_call.id)
                if output_payload.get("status") == "skipped":
                    self._skip_action(action, output_payload=output_payload)
                else:
                    self._complete_action(action, output_payload=output_payload)
            else:
                self._fail_action(action, reason="unsupported_action_type")
        except Exception as exc:
            if action.action_type == WorkflowActionType.WORK_SESSION:
                self._mark_work_session_failed(action, reason=str(exc))
            self._fail_action(action, reason=str(exc))
            self._finalize_tool_call(
                tool_call,
                status=ToolCallStatus.FAILED,
                output_summary=str(exc),
                output_payload={"error": str(exc)},
            )
            raise
        else:
            self._finalize_tool_call(
                tool_call,
                status=ToolCallStatus.COMPLETED if action.status != WorkflowActionStatus.FAILED else ToolCallStatus.FAILED,
                output_summary=f"Action {action.action_type.value} ended with {action.status.value}.",
                output_payload=action.output_payload or {},
            )
        return action

    def _execute_work_session(self, action: WorkflowAction) -> dict[str, Any]:
        goal = self._goal_from_action(action)
        work_session_payload = self._work_session_payload(goal)
        session_type = str(work_session_payload.get("session_type") or "").strip() if work_session_payload else None

        existing = (
            self.work_session_repository.find_by_workflow_action_and_session_type(action.id, session_type)
            if session_type
            else self.work_session_repository.find_by_workflow_action(action.id)
        )
        if existing is not None and existing.status == WorkSessionStatus.COMPLETED and (existing.rollup_report or not work_session_payload):
            if work_session_payload:
                self._finalize_domain_goal(goal)
            return {
                "work_session_id": existing.id,
                "status": existing.status.value,
                "reused": True,
                "session_type": existing.session_type,
                "domain": existing.domain,
            }

        work_session = existing
        if work_session is None:
            work_session = WorkSession(
                run_id=action.run_id,
                workflow_action_id=action.id,
                owner_agent_id=goal.owner_agent_id or self._owner_agent_id(goal),
                goal_id=goal.id,
                title=f"Work Session: {goal.title}",
                status=WorkSessionStatus.RUNNING,
                session_type=session_type,
                domain=str(work_session_payload.get("domain") or "").strip() or None if work_session_payload else None,
                input_context_pack_id=None,
                summary="",
                started_at=now_utc(),
                rollup_report={},
            )
            self.session.add(work_session)
            self.session.flush()
            self.event_store.append_event(
                run_id=action.run_id,
                source_type="work_session",
                source_id=work_session.id,
                event_type=EventType.WORK_SESSION_STARTED,
                summary=f"Work session started for goal {goal.title}.",
                payload={
                    "work_session_id": work_session.id,
                    "goal_id": goal.id,
                    "workflow_action_id": action.id,
                    "session_type": session_type,
                    "domain": work_session.domain,
                },
            )

        if work_session_payload:
            run = self.session.get(Run, action.run_id)
            if run is None:
                raise RuntimeError(f"Run {action.run_id} not found.")
            result = self.domain_sessions.run_domain_work_session(
                run=run,
                goal=goal,
                workflow_action_id=action.id,
                work_session=work_session,
            )
            self.event_store.append_event(
                run_id=action.run_id,
                source_type="work_session",
                source_id=work_session.id,
                event_type=EventType.WORK_SESSION_COMPLETED,
                summary=f"Work session completed for goal {goal.title}.",
                payload={
                    "work_session_id": work_session.id,
                    "goal_id": goal.id,
                    "workflow_action_id": action.id,
                    "decision_ids": result.decision_ids,
                    "agent_session_ids": result.agent_session_ids,
                },
            )
            self._finalize_domain_goal(goal)
            if work_session.domain in {"product", "cto"}:
                self._maybe_enqueue_phase03_review_action(run_id=action.run_id)
            return {
                "work_session_id": work_session.id,
                "status": work_session.status.value,
                "session_type": work_session.session_type,
                "domain": work_session.domain,
                "decision_ids": result.decision_ids,
                "agent_session_ids": result.agent_session_ids,
            }

        summary = summarize_work_session(goal)
        finalize_work_session(
            work_session,
            summary=summary,
            rollup_report=build_rollup_report(
                owner="project_director",
                goal=goal,
                summary=summary,
                blockers=list(goal.blockers),
            ),
        )
        work_session.ended_at = now_utc()
        self.event_store.append_event(
            run_id=action.run_id,
            source_type="work_session",
            source_id=work_session.id,
            event_type=EventType.WORK_SESSION_COMPLETED,
            summary=f"Work session completed for goal {goal.title}.",
            payload={"work_session_id": work_session.id, "goal_id": goal.id, "workflow_action_id": action.id},
        )
        return {"work_session_id": work_session.id, "status": work_session.status.value}

    def _execute_review_task(self, action: WorkflowAction) -> dict[str, Any]:
        goal = self._goal_from_action(action)
        artifact_payload = self._artifact_payload(goal)
        if isinstance(artifact_payload, dict):
            return self._execute_artifact_review(action, goal=goal, artifact_payload=artifact_payload)
        if self._work_session_payload(goal) is None and not self._run_has_phase03_rollups(action.run_id):
            recommendation = "await_human_review"
            if action.input_payload.get("recommend_goal_status") == GoalStatus.NEEDS_ARBITRATION.value:
                self.goal_engine.transition_goal(
                    goal_id=goal.id,
                    new_status=GoalStatus.NEEDS_ARBITRATION,
                    reason="review task escalated goal to arbitration",
                    changed_by="control_plane.dispatcher.review_task",
                )
                recommendation = "escalate_to_arbitration"
            return {
                "goal_id": goal.id,
                "review_mode": "phase02_fallback",
                "recommendation": recommendation,
                "notes": "Phase 02 review task remains observational and does not validate the goal.",
            }

        run = self.session.get(Run, action.run_id)
        if run is None:
            raise RuntimeError(f"Run {action.run_id} not found.")
        review_kind = str(action.input_payload.get("review_kind") or "cross_artifact_consistency_review").strip()
        result = self.review_supervisor_service.run_review(
            run=run,
            goal=goal,
            workflow_action=action,
            review_kind=review_kind,
        )
        signal = str(result.report.get("overall_signal") or "minor_issues").strip()
        recommendation = "reviewed"
        if signal in {"needs_arbitration", "blocked"} or action.input_payload.get(
            "recommend_goal_status"
        ) == GoalStatus.NEEDS_ARBITRATION.value:
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.NEEDS_ARBITRATION,
                reason="review task escalated goal to arbitration",
                changed_by="control_plane.dispatcher.review_task",
            )
            recommendation = "escalate_to_arbitration"
        elif signal == "needs_revision":
            recommendation = "needs_revision"
        elif goal.status == GoalStatus.NEEDS_REVIEW:
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.VALIDATED,
                reason="review task completed without blocking issues",
                changed_by="control_plane.dispatcher.review_task",
            )
        return {
            "goal_id": goal.id,
            "review_mode": review_kind,
            "recommendation": recommendation,
            "overall_signal": signal,
            "review_agent_session_id": result.agent_session_id,
            "review_report": result.report,
            "review_context_pack_id": result.context_pack_id,
            "reused": result.reused,
        }

    def _execute_artifact_generation(self, action: WorkflowAction) -> dict[str, Any]:
        goal = self._goal_from_action(action)
        artifact_payload = self._artifact_payload(goal)
        if not isinstance(artifact_payload, dict):
            raise RuntimeError(f"Workflow action {action.id} is missing artifact metadata.")
        run = self.session.get(Run, action.run_id)
        if run is None:
            raise RuntimeError(f"Run {action.run_id} not found.")
        artifact_key = str(artifact_payload.get("artifact_key") or "").strip()
        spec = artifact_spec_by_key(artifact_key)
        result = self.artifact_manager.generate_for_goal(
            run=run,
            goal=goal,
            workflow_action=action,
            spec=spec,
            force_retry_failed=bool(action.input_payload.get("force_retry_failed")),
        )
        payload = result.version.structured_payload if result.version is not None and result.version.structured_payload else {}
        readiness_status = str(payload.get("readiness_status") or "").strip()
        readiness_blockers = [str(item).strip() for item in payload.get("readiness_blockers", []) if str(item).strip()]
        if readiness_status == "blocked":
            goal.blockers = [{"label": item, "critical": True} for item in readiness_blockers] or goal.blockers
            if goal.status == GoalStatus.BLOCKED:
                self.goal_engine.transition_goal(
                    goal_id=goal.id,
                    new_status=GoalStatus.NEEDS_INPUT,
                    reason="artifact generation produced an explicit readiness gap",
                    changed_by="control_plane.dispatcher.artifact_generation",
                )
        else:
            if goal.blockers:
                goal.blockers = []
            if goal.status in {GoalStatus.BLOCKED, GoalStatus.NEEDS_INPUT}:
                self.goal_engine.transition_goal(
                    goal_id=goal.id,
                    new_status=GoalStatus.IN_PROGRESS,
                    reason="artifact generation completed",
                    changed_by="control_plane.dispatcher.artifact_generation",
                )
            if goal.status == GoalStatus.IN_PROGRESS:
                self.goal_engine.transition_goal(
                    goal_id=goal.id,
                    new_status=GoalStatus.NEEDS_REVIEW,
                    reason="artifact generated and awaiting coherence review",
                    changed_by="control_plane.dispatcher.artifact_generation",
                )
        return {
            "artifact_id": result.artifact.id,
            "artifact_key": result.artifact.artifact_key,
            "artifact_version_id": result.version.id if result.version is not None else None,
            "status": result.artifact.status.value,
            "readiness_status": readiness_status or None,
            "readiness_blockers": readiness_blockers,
            "context_pack_id": result.context_pack_id,
            "dedupe_key": result.dedupe_key,
            "source_hash": result.source_hash,
            "skipped": result.skipped,
            "created_artifact": result.created_artifact,
        }

    def _execute_artifact_review(self, action: WorkflowAction, *, goal: Goal, artifact_payload: dict[str, Any]) -> dict[str, Any]:
        run = self.session.get(Run, action.run_id)
        if run is None:
            raise RuntimeError(f"Run {action.run_id} not found.")
        artifact_key = str(artifact_payload.get("artifact_key") or "").strip()
        artifact = self.artifact_repository.find_by_run_and_key(run.id, artifact_key)
        if artifact is None:
            raise RuntimeError(f"Artifact {artifact_key} does not exist for run {run.id}.")
        version = self.artifact_manager.get_current_version(artifact.id)
        if version is None:
            raise RuntimeError(f"Artifact {artifact_key} has no current version to review.")
        result = self.review_supervisor_service.run_review(
            run=run,
            goal=goal,
            workflow_action=action,
            review_kind=str(action.input_payload.get("review_kind") or "artifact_quality_review").strip(),
            artifact=artifact,
            version=version,
        )
        overall_signal = str(result.report.get("overall_signal") or "minor_issues").strip()
        version_payload = dict(version.structured_payload or {})
        readiness_status = str(version_payload.get("readiness_status") or "").strip()
        if overall_signal in {"needs_arbitration", "blocked"}:
            artifact.status = ArtifactStatus.BLOCKED
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.NEEDS_ARBITRATION,
                reason="artifact coherence review reported a blocked signal",
                changed_by="control_plane.dispatcher.artifact_review",
            )
            recommendation = "needs_arbitration"
        elif overall_signal == "needs_revision":
            artifact.status = ArtifactStatus.NEEDS_REVISION
            recommendation = "needs_revision"
        else:
            artifact.status = (
                ArtifactStatus.READY_FOR_FINALIZATION
                if readiness_status == "ready_for_finalization"
                else ArtifactStatus.REVIEWED
            )
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.VALIDATED,
                reason="artifact coherence review completed",
                changed_by="control_plane.dispatcher.artifact_review",
            )
            recommendation = "reviewed"
        artifact.metadata_payload = {
            **(artifact.metadata_payload or {}),
            "latest_review_agent_session_id": result.agent_session_id,
            "latest_review_context_pack_id": result.context_pack_id,
            "latest_review_model_call_id": result.model_call_id,
            "latest_review_report": result.report,
        }
        return {
            "artifact_id": artifact.id,
            "artifact_key": artifact.artifact_key,
            "artifact_version_id": version.id,
            "review_mode": str(action.input_payload.get("review_kind") or "artifact_quality_review"),
            "overall_signal": overall_signal,
            "recommendation": recommendation,
            "review_agent_session_id": result.agent_session_id,
            "review_context_pack_id": result.context_pack_id,
            "review_model_call_id": result.model_call_id,
            "review_report": result.report,
            "reused": result.reused,
        }

    def _execute_decision_arbitration(self, action: WorkflowAction) -> dict[str, Any]:
        goal = self._goal_from_action(action, allow_missing=True)
        if self._should_use_placeholder_arbitration(action, goal):
            return self._create_placeholder_arbitration_decision(action, goal)
        if goal is None:
            raise RuntimeError(f"Workflow action {action.id} does not reference a goal for arbitration.")
        run = self.session.get(Run, action.run_id)
        if run is None:
            raise RuntimeError(f"Run {action.run_id} not found.")
        result = self.arbitration_service.run_arbitration(
            run=run,
            goal=goal,
            workflow_action=action,
            source_payload=self._source_payload_from_action(action),
            force_retry=bool(action.input_payload.get("force_retry")),
        )
        if goal.status == GoalStatus.NEEDS_ARBITRATION and not result.result.get("requires_user_input"):
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.IN_PROGRESS,
                reason="decision arbitration completed",
                changed_by="control_plane.dispatcher.decision_arbitration",
            )
        return {
            "goal_id": goal.id,
            "arbitration_agent_session_id": result.agent_session_id,
            "arbitration_context_pack_id": result.context_pack_id,
            "arbitration_model_call_id": result.model_call_id,
            "decision_ids": result.decision_ids,
            "arbitration_result": result.result,
            "reused": result.reused,
        }

    def _execute_cross_team_discussion(self, action: WorkflowAction) -> dict[str, Any]:
        goal = self._goal_from_action(action)
        run = self.session.get(Run, action.run_id)
        if run is None:
            raise RuntimeError(f"Run {action.run_id} not found.")
        source_payload = self._source_payload_from_action(action)
        participants = source_payload.get("participants")
        if not isinstance(participants, list) or not participants:
            participants = ["product_supervisor", "cto_supervisor", "review_supervisor", "project_director"]
        result = self.discussion_manager.run_discussion(
            run=run,
            goal=goal,
            workflow_action=action,
            objective=str(source_payload.get("objective") or source_payload.get("reason") or "Resolve the latest cross-team contradiction.").strip(),
            participants=[str(item).strip() for item in participants if str(item).strip()],
            source_bundle=None,
            source_payload=source_payload,
            max_rounds=int(source_payload.get("max_rounds") or 4),
            budget_tokens=source_payload.get("budget_tokens"),
            force_retry=bool(action.input_payload.get("force_retry")),
        )
        return {
            "goal_id": goal.id,
            "discussion_id": result.discussion_id,
            "discussion_context_pack_id": result.context_pack_id,
            "discussion_round_ids": result.round_ids,
            "discussion_agent_session_ids": result.agent_session_ids,
            "discussion_summary": result.summary,
            "reused": result.reused,
        }

    def _execute_artifact_revision(self, action: WorkflowAction) -> dict[str, Any]:
        goal = self._goal_from_action(action)
        run = self.session.get(Run, action.run_id)
        if run is None:
            raise RuntimeError(f"Run {action.run_id} not found.")
        result = self.artifact_revision_service.revise_artifact(
            run=run,
            goal=goal,
            workflow_action=action,
            revision_payload=self._source_payload_from_action(action),
        )
        return {
            "goal_id": goal.id,
            "artifact_id": result.artifact_id,
            "artifact_version_id": result.artifact_version_id,
            "artifact_revision_context_pack_id": result.context_pack_id,
            "dedupe_key": result.dedupe_key,
            "source_hash": result.source_hash,
            "skipped": result.skipped,
        }

    def _execute_run_finalization(self, action: WorkflowAction) -> dict[str, Any]:
        run = self.session.get(Run, action.run_id)
        if run is None:
            raise RuntimeError(f"Run {action.run_id} not found.")
        self.event_store.append_event(
            run_id=action.run_id,
            source_type="workflow_action",
            source_id=action.id,
            event_type=EventType.RUN_FINALIZATION_REQUESTED,
            summary="Run finalization requested.",
            payload={
                "workflow_action_id": action.id,
                "trigger_id": action.trigger_id,
                "dedupe_key": action.dedupe_key,
            },
        )
        result = self.run_finalization_service.finalize(run=run, workflow_action=action)
        return result.model_dump(mode="json")

    def _should_use_placeholder_arbitration(self, action: WorkflowAction, goal: Goal | None) -> bool:
        if goal is None:
            return False
        phase03 = self._phase03_payload(goal)
        phase04 = goal.validation_criteria.get("phase04_artifact")
        trigger_type = str(action.input_payload.get("trigger_type") or "").strip()
        source_payload = self._source_payload_from_action(action)
        return (
            phase03 is None
            and not isinstance(phase04, dict)
            and trigger_type == "goal_blocked"
            and not source_payload.get("decision_question")
            and not source_payload.get("source_refs")
        )

    def _create_placeholder_arbitration_decision(self, action: WorkflowAction, goal: Goal | None) -> dict[str, Any]:
        existing = self.decision_repository.find_by_workflow_action(action.id)
        if existing is not None:
            return {"decision_id": existing.id, "status": existing.status.value, "reused": True}

        decision = Decision(
            run_id=action.run_id,
            workflow_action_id=action.id,
            goal_id=goal.id if goal is not None else None,
            source_agent_session_id=None,
            source_work_session_id=None,
            source_arbitration_agent_session_id=None,
            source_discussion_id=None,
            title=f"Decision for {goal.title}" if goal is not None else "Workflow decision",
            description="Control-plane arbitration packet created for an unresolved goal state.",
            status=DecisionStatus.PROPOSED,
            decision_type=decision_type_for_goal(goal),
            owner_agent_id=self._owner_agent_id(goal),
            rationale="Goal state requires an explicit arbitration step before deeper execution.",
            alternatives_considered=[],
            payload=build_decision_payload(
                goal=goal,
                rationale="Goal state requires an explicit arbitration step before deeper execution.",
            ),
            arbitration_payload=None,
        )
        self.session.add(decision)
        self.session.flush()
        self.event_store.append_event(
            run_id=action.run_id,
            source_type="decision",
            source_id=decision.id,
            event_type=EventType.DECISION_PROPOSED,
            summary=f"Decision proposed for action {action.id}.",
            payload={
                "run_id": action.run_id,
                "goal_id": decision.goal_id,
                "workflow_action_id": action.id,
                "work_session_id": None,
                "agent_session_id": None,
                "context_pack_id": None,
                "agent_id": decision.owner_agent_id,
                "role": "project_director",
                "decision_id": decision.id,
                "decision_type": decision.decision_type.value,
            },
        )
        return {"decision_id": decision.id, "status": decision.status.value}

    def _goal_from_action(self, action: WorkflowAction, *, allow_missing: bool = False) -> Goal | None:
        source_type = action.input_payload.get("source_type")
        source_id = action.input_payload.get("source_id")
        if source_type == "goal" and isinstance(source_id, str):
            return self.goal_repository.get_required(source_id)
        trigger_payload = action.input_payload.get("trigger_payload")
        if isinstance(trigger_payload, dict):
            trigger_goal_id = trigger_payload.get("goal_id")
            if isinstance(trigger_goal_id, str) and trigger_goal_id.strip():
                return self.goal_repository.get_required(trigger_goal_id)
        goal_id = action.input_payload.get("goal_id")
        if isinstance(goal_id, str) and goal_id.strip():
            return self.goal_repository.get_required(goal_id)
        if allow_missing:
            return None
        raise RuntimeError(f"Workflow action {action.id} does not reference a goal source.")

    def _owner_agent_id(self, goal: Goal | None) -> str:
        if goal is not None and goal.owner_agent_id:
            return goal.owner_agent_id
        project_director = self.session.scalar(select(Agent).where(Agent.slug == "project_director"))
        if project_director is None:
            raise RuntimeError("Project Director agent must exist before dispatching control plane actions.")
        return project_director.id

    def _phase03_payload(self, goal: Goal) -> dict[str, Any] | None:
        payload = goal.validation_criteria.get("phase03")
        return payload if isinstance(payload, dict) else None

    def _work_session_payload(self, goal: Goal) -> dict[str, Any] | None:
        payload = goal.validation_criteria.get("phase06_work_session")
        if isinstance(payload, dict):
            return payload
        return self._phase03_payload(goal)

    def _artifact_payload(self, goal: Goal) -> dict[str, Any] | None:
        for key in ("phase06_artifact", "phase04_artifact"):
            payload = goal.validation_criteria.get(key)
            if isinstance(payload, dict):
                return payload
        return None

    def _finalize_domain_goal(self, goal: Goal) -> None:
        if goal.blockers:
            goal.blockers = []
        if goal.status == GoalStatus.BLOCKED:
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.IN_PROGRESS,
                reason="phase03 domain work completed and cleared blockers",
                changed_by="control_plane.dispatcher.work_session",
            )
        if goal.status == GoalStatus.IN_PROGRESS:
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.VALIDATED,
                reason="domain work produced the expected rollup and decisions",
                changed_by="control_plane.dispatcher.work_session",
            )

    def _finalize_phase03_goal(self, goal: Goal) -> None:
        self._finalize_domain_goal(goal)

    def _source_payload_from_action(self, action: WorkflowAction) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        trigger_payload = action.input_payload.get("trigger_payload")
        if isinstance(trigger_payload, dict):
            payload.update(trigger_payload)
        payload.update(action.input_payload)
        return payload

    def _maybe_enqueue_phase03_review_action(self, *, run_id: str) -> WorkflowAction | None:
        work_sessions = self.work_session_repository.list_by_run(run_id)
        completed_domains = {
            work_session.domain
            for work_session in work_sessions
            if work_session.status == WorkSessionStatus.COMPLETED and work_session.rollup_report and work_session.domain
        }
        if not {"product", "cto"}.issubset(completed_domains):
            return None

        global_goal = self.goal_repository.get_global_goal(run_id)
        if global_goal is None:
            return None
        dedupe_key = f"phase03-review:{global_goal.id}:v1"
        existing = self.workflow_action_repository.find_equivalent(
            trigger_id=None,
            action_type=WorkflowActionType.REVIEW_TASK.value,
            dedupe_key=dedupe_key,
        )
        if existing is not None:
            return existing

        product_session = next(
            (
                work_session
                for work_session in reversed(work_sessions)
                if work_session.domain == "product" and work_session.status == WorkSessionStatus.COMPLETED
            ),
            None,
        )
        cto_session = next(
            (
                work_session
                for work_session in reversed(work_sessions)
                if work_session.domain == "cto" and work_session.status == WorkSessionStatus.COMPLETED
            ),
            None,
        )

        review_action = WorkflowAction(
            run_id=run_id,
            trigger_id=None,
            dedupe_key=dedupe_key,
            action_type=WorkflowActionType.REVIEW_TASK,
            requested_by="control_plane.dispatcher.phase03",
            assigned_to="review_supervisor",
            status=WorkflowActionStatus.PENDING,
            reason="Phase 03 Product and CTO rollups completed; request structured supervisor review.",
            input_payload={
                "source_type": "goal",
                "source_id": global_goal.id,
                "phase03_review": True,
                "product_work_session_id": product_session.id if product_session else None,
                "cto_work_session_id": cto_session.id if cto_session else None,
            },
        )
        self.session.add(review_action)
        self.session.flush()
        self.event_store.append_event(
            run_id=run_id,
            source_type="workflow_action",
            source_id=review_action.id,
            event_type=EventType.WORKFLOW_ACTION_CREATED,
            summary=review_action.reason,
            payload={
                "workflow_action_id": review_action.id,
                "trigger_id": None,
                "action_type": review_action.action_type.value,
                "dedupe_key": review_action.dedupe_key,
            },
        )
        return review_action

    def _run_has_phase03_rollups(self, run_id: str) -> bool:
        work_sessions = self.work_session_repository.list_by_run(run_id)
        return any(work_session.domain in {"product", "cto"} for work_session in work_sessions)

    def _execute_context_compression(self, action: WorkflowAction) -> dict[str, Any]:
        return self.context_compressor.execute(action)

    def _execute_second_brain_update(self, action: WorkflowAction) -> dict[str, Any]:
        return self.second_brain_update_service.execute(action)

    def _execute_repo_exploration(self, action: WorkflowAction, *, parent_tool_call_id: str | None) -> dict[str, Any]:
        goal = self._goal_from_action(action, allow_missing=True)
        payload = self._source_payload_from_action(action)
        run = self.session.get(Run, action.run_id)
        run_config = run.config if run is not None and isinstance(run.config, dict) else {}
        return self.tool_executor.execute(
            tool_name="repo.explore",
            context=ToolContext(
                session=self.session,
                settings=self.settings,
                event_store=self.event_store,
                run_id=action.run_id,
                workflow_action_id=action.id,
                goal_id=goal.id if goal is not None else None,
                parent_tool_call_id=parent_tool_call_id,
                agent_role=action.assigned_to,
                run_config=run_config,
                sandbox_manager=self.sandbox_manager,
                context_broker=self.context_broker,
            ),
            input_payload={
                "target": payload.get("target") or ".",
                "target_type": payload.get("target_type") or "local_repo",
                "query": payload.get("query") or payload.get("reason") or "",
                "include_diff": payload.get("include_diff", True),
                "source_refs": payload.get("source_refs") or [],
            },
            reason=action.reason,
        )

    def _execute_prototype_task(self, action: WorkflowAction, *, parent_tool_call_id: str | None) -> dict[str, Any]:
        goal = self._goal_from_action(action, allow_missing=True)
        payload = self._source_payload_from_action(action)
        run = self.session.get(Run, action.run_id)
        run_config = run.config if run is not None and isinstance(run.config, dict) else {}
        if "files" not in payload:
            payload["files"] = [
                {
                    "path": "prototype_task.py",
                    "content": (
                        "from pathlib import Path\n"
                        "Path('../artifacts/prototype-result.txt').write_text('charlotte prototype ok\\n', encoding='utf-8')\n"
                        "print('charlotte prototype ok')\n"
                    ),
                }
            ]
        if "commands" not in payload:
            payload["commands"] = [
                {
                    "command": ["python3", "prototype_task.py"],
                    "cwd": ".",
                    "timeout_ms": 30_000,
                    "reason": "default observable prototype smoke",
                }
            ]
        return self.tool_executor.execute(
            tool_name="prototype.run",
            context=ToolContext(
                session=self.session,
                settings=self.settings,
                event_store=self.event_store,
                run_id=action.run_id,
                workflow_action_id=action.id,
                goal_id=goal.id if goal is not None else None,
                parent_tool_call_id=parent_tool_call_id,
                agent_role=action.assigned_to,
                run_config=run_config,
                sandbox_manager=self.sandbox_manager,
                context_broker=self.context_broker,
            ),
            input_payload=payload,
            reason=action.reason,
        )

    def _execute_research_task(self, action: WorkflowAction, *, parent_tool_call_id: str | None) -> dict[str, Any]:
        payload = self._source_payload_from_action(action)
        run = self.session.get(Run, action.run_id)
        run_config = run.config if run is not None and isinstance(run.config, dict) else {}
        return self.tool_executor.execute(
            tool_name="web.search",
            context=ToolContext(
                session=self.session,
                settings=self.settings,
                event_store=self.event_store,
                run_id=action.run_id,
                workflow_action_id=action.id,
                parent_tool_call_id=parent_tool_call_id,
                agent_role=action.assigned_to,
                run_config=run_config,
                sandbox_manager=self.sandbox_manager,
                context_broker=self.context_broker,
            ),
            input_payload={"query": payload.get("query") or payload.get("reason") or ""},
            reason=action.reason,
        )

    def _complete_action(self, action: WorkflowAction, *, output_payload: dict[str, Any]) -> None:
        action.status = WorkflowActionStatus.COMPLETED
        action.output_payload = output_payload
        action.ended_at = now_utc()
        self.event_store.append_event(
            run_id=action.run_id,
            source_type="workflow_action",
            source_id=action.id,
            event_type=EventType.WORKFLOW_ACTION_COMPLETED,
            summary=f"Workflow action {action.action_type.value} completed.",
            payload={"workflow_action_id": action.id, "output_payload": output_payload},
        )

    def _skip_action(self, action: WorkflowAction, *, output_payload: dict[str, Any]) -> None:
        action.status = WorkflowActionStatus.SKIPPED
        action.output_payload = output_payload
        action.ended_at = now_utc()
        self.event_store.append_event(
            run_id=action.run_id,
            source_type="workflow_action",
            source_id=action.id,
            event_type=EventType.WORKFLOW_ACTION_SKIPPED,
            summary=f"Workflow action {action.action_type.value} skipped.",
            payload={"workflow_action_id": action.id, "output_payload": output_payload},
        )

    def _fail_action(self, action: WorkflowAction, *, reason: str) -> None:
        action.status = WorkflowActionStatus.FAILED
        action.output_payload = {"error": reason}
        action.ended_at = now_utc()
        self.event_store.append_event(
            run_id=action.run_id,
            source_type="workflow_action",
            source_id=action.id,
            event_type=EventType.WORKFLOW_ACTION_FAILED,
            summary=f"Workflow action {action.action_type.value} failed.",
            payload={"workflow_action_id": action.id, "error": reason},
        )

    def _mark_work_session_failed(self, action: WorkflowAction, *, reason: str) -> None:
        work_session = self.work_session_repository.find_by_workflow_action(action.id)
        if work_session is None:
            return
        if work_session.status in {WorkSessionStatus.COMPLETED, WorkSessionStatus.CANCELLED, WorkSessionStatus.FAILED}:
            return
        work_session.status = WorkSessionStatus.FAILED
        work_session.ended_at = now_utc()
        work_session.summary = reason[:1000]

    def _start_tool_call(self, action: WorkflowAction) -> ToolCall:
        tool_call = ToolCall(
            run_id=action.run_id,
            workflow_action_id=action.id,
            agent_session_id=None,
            tool_name=f"control_plane.{action.action_type.value}",
            input_payload=action.input_payload,
            output_summary="pending",
            output_payload=None,
            status=ToolCallStatus.RUNNING,
            started_at=now_utc(),
        )
        self.session.add(tool_call)
        self.session.flush()
        return tool_call

    def _finalize_tool_call(
        self,
        tool_call: ToolCall,
        *,
        status: ToolCallStatus,
        output_summary: str,
        output_payload: dict[str, Any],
    ) -> None:
        tool_call.status = status
        tool_call.output_summary = output_summary
        tool_call.output_payload = output_payload
        tool_call.ended_at = now_utc()
        if tool_call.started_at is not None and tool_call.ended_at is not None:
            tool_call.duration_ms = int((tool_call.ended_at - tool_call.started_at).total_seconds() * 1000)
        self.event_store.append_event(
            run_id=tool_call.run_id,
            source_type="tool_call",
            source_id=tool_call.id,
            event_type=EventType.TOOL_CALLED,
            summary=output_summary,
            payload={
                "tool_call_id": tool_call.id,
                "tool_name": tool_call.tool_name,
                "status": tool_call.status.value,
                "duration_ms": tool_call.duration_ms,
            },
        )
