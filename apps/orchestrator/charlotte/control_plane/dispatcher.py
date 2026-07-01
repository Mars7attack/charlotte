from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.agents.registry import AgentRegistry
from charlotte.config.settings import Settings, get_settings
from charlotte.context.broker import ContextBroker
from charlotte.control_plane.actions import is_action_executable
from charlotte.control_plane.decisions import build_decision_payload, decision_type_for_goal
from charlotte.control_plane.work_sessions import build_rollup_report, finalize_work_session, summarize_work_session
from charlotte.goals.engine import GoalEngine
from charlotte.llm.model_router import ModelRouter
from charlotte.llm.openrouter import OpenRouterClient
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    Decision,
    DecisionStatus,
    EventType,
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
from charlotte.second_brain.store import SecondBrainStore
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
        self.domain_sessions = DomainSessionService(
            session=session,
            settings=self.settings,
            event_store=event_store,
            registry=self.registry,
            model_router=self.model_router,
            context_builder=self.context_broker.builder,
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
            elif action.action_type == WorkflowActionType.REVIEW_TASK:
                output_payload = self._execute_review_task(action)
                self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.DECISION_ARBITRATION:
                output_payload = self._execute_decision_arbitration(action)
                self._complete_action(action, output_payload=output_payload)
            elif action.action_type == WorkflowActionType.RUN_FINALIZATION:
                output_payload = {"status": "completed", "reason": "all_required_goals_validated"}
                self._skip_action(action, output_payload=output_payload)
            else:
                self._fail_action(action, reason="unsupported_action_type")
        except Exception as exc:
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
        phase03 = self._phase03_payload(goal)
        session_type = str(phase03.get("session_type") or "").strip() if phase03 else None

        existing = (
            self.work_session_repository.find_by_workflow_action_and_session_type(action.id, session_type)
            if session_type
            else self.work_session_repository.find_by_workflow_action(action.id)
        )
        if existing is not None and existing.status == WorkSessionStatus.COMPLETED and (existing.rollup_report or not phase03):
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
                domain=str(phase03.get("domain") or "").strip() or None if phase03 else None,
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

        if phase03:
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
        if self._phase03_payload(goal) is None and not self._run_has_phase03_rollups(action.run_id):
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
        result = self.domain_sessions.run_review_action(
            run=run,
            goal=goal,
            workflow_action_id=action.id,
        )
        recommendation = "await_human_review"
        if result.report.get("overall_signal") == "blocked" or action.input_payload.get(
            "recommend_goal_status"
        ) == GoalStatus.NEEDS_ARBITRATION.value:
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.NEEDS_ARBITRATION,
                reason="review task escalated goal to arbitration",
                changed_by="control_plane.dispatcher.review_task",
            )
            recommendation = "escalate_to_arbitration"
        return {
            "goal_id": goal.id,
            "review_mode": "phase03_structured",
            "recommendation": recommendation,
            "overall_signal": result.report.get("overall_signal"),
            "review_agent_session_id": result.execution.agent_session.id,
            "review_report": result.report,
        }

    def _execute_decision_arbitration(self, action: WorkflowAction) -> dict[str, Any]:
        existing = self.decision_repository.find_by_workflow_action(action.id)
        if existing is not None:
            return {"decision_id": existing.id, "status": existing.status.value, "reused": True}

        goal = self._goal_from_action(action, allow_missing=True)
        decision = Decision(
            run_id=action.run_id,
            workflow_action_id=action.id,
            goal_id=goal.id if goal is not None else None,
            source_agent_session_id=None,
            source_work_session_id=None,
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
