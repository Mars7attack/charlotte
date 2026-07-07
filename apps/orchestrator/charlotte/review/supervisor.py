from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import ArtifactSourceRef
from charlotte.artifacts.idempotency import stable_hash
from charlotte.context.broker import ContextBroker
from charlotte.contracts.validation import OutputContractValidator
from charlotte.goals.engine import GoalEngine
from charlotte.llm.model_router import ModelRouter
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    AgentSessionStatus,
    Artifact,
    ArtifactVersion,
    EventType,
    Goal,
    GoalStatus,
    RoleSnapshot,
    RoleSnapshotRole,
    Run,
    Trigger,
    TriggerStatus,
    TriggerType,
    ValidationStatus,
    WorkflowAction,
)
from charlotte.review.quality_signals import normalize_quality_signals, normalize_revision_requests
from charlotte.review.revision_planner import RevisionPlanner
from charlotte.review.source_resolver import ReviewSourceResolver


def now_utc() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class ReviewExecutionResult:
    report: dict[str, Any]
    agent_session_id: str
    context_pack_id: str
    model_call_id: str | None
    dedupe_key: str
    source_hash: str
    reused: bool = False


class ReviewSupervisorService:
    def __init__(
        self,
        *,
        session: Session,
        event_store: EventStore,
        context_broker: ContextBroker,
        model_router: ModelRouter,
        goal_engine: GoalEngine,
        validator: OutputContractValidator | None = None,
        repo_root: Path | None = None,
        source_resolver: ReviewSourceResolver | None = None,
        revision_planner: RevisionPlanner | None = None,
    ) -> None:
        self.session = session
        self.event_store = event_store
        self.context_broker = context_broker
        self.model_router = model_router
        self.goal_engine = goal_engine
        self.validator = validator or OutputContractValidator()
        self.repo_root = repo_root or Path.cwd()
        self.source_resolver = source_resolver or ReviewSourceResolver(session)
        self.revision_planner = revision_planner or RevisionPlanner()

    def run_review(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        review_kind: str,
        artifact: Artifact | None = None,
        version: ArtifactVersion | None = None,
        force_retry: bool = False,
    ) -> ReviewExecutionResult:
        review_agent = self._require_agent("review_supervisor")
        bundle = self.source_resolver.resolve(
            run=run,
            goal=goal,
            review_kind=review_kind,
            artifact=artifact,
            version=version,
        )
        dedupe_key = stable_hash(
            {
                "run_id": run.id,
                "workflow_action_id": workflow_action.id,
                "review_kind": review_kind,
                "reviewed_source_ids": [f"{ref.source_type}:{ref.source_id}" for ref in bundle.source_refs],
                "source_hash": bundle.source_hash,
                "contract_version": "2.0",
            }
        )
        if not force_retry:
            existing = self._existing_review_session(dedupe_key)
            if existing is not None:
                self.event_store.append_event(
                    run_id=run.id,
                    source_type="agent_session",
                    source_id=existing.id,
                    event_type=EventType.REVIEW_SKIPPED,
                    summary=f"Review {review_kind} reused from an identical source set.",
                    payload={
                        "goal_id": goal.id,
                        "workflow_action_id": workflow_action.id,
                        "review_agent_session_id": existing.id,
                        "review_kind": review_kind,
                        "dedupe_key": dedupe_key,
                    },
                )
                return ReviewExecutionResult(
                    report=dict(existing.output_payload or {}),
                    agent_session_id=existing.id,
                    context_pack_id=existing.context_pack_id or "",
                    model_call_id=None,
                    dedupe_key=dedupe_key,
                    source_hash=bundle.source_hash,
                    reused=True,
                )

        input_sources = [f"{ref.source_type}:{ref.source_id}" for ref in bundle.source_refs]
        payload = {
            "schema_name": "context_pack",
            "schema_version": "phase05.v1",
            "contract_version": "1.0",
            "type": "artifact_review" if artifact is not None else "supervisor_review",
            "review_kind": review_kind,
            "goal": {
                "id": goal.id,
                "title": goal.title,
                "description": goal.description,
                "status": goal.status.value,
            },
            "reviewed_sources": bundle.source_ref_payloads(),
            "current_artifacts": [
                {
                    "artifact_id": item.id,
                    "artifact_key": item.artifact_key,
                    "artifact_type": item.artifact_type.value,
                    "status": item.status.value,
                    "current_version_id": item.current_version_id,
                }
                for item in bundle.current_artifacts
            ],
            "decisions": [
                {
                    "decision_id": item.id,
                    "title": item.title,
                    "status": item.status.value,
                    "decision_type": item.decision_type.value,
                    "rationale": item.rationale,
                    "payload": item.payload,
                }
                for item in bundle.decisions
            ],
            "prior_reviews": [item.output_payload for item in bundle.prior_reviews if item.output_payload],
        }
        context_pack = self.context_broker.build_custom_context_pack(
            run=run,
            goal=goal,
            agent_id=review_agent.id,
            context_type="artifact_review" if artifact is not None else "supervisor_review",
            input_sources=input_sources,
            payload=payload,
        )
        agent_session = AgentSession(
            run_id=run.id,
            agent_id=review_agent.id,
            work_session_id=None,
            workflow_action_id=workflow_action.id,
            context_pack_id=context_pack.id,
            status=AgentSessionStatus.RUNNING,
            started_at=now_utc(),
            output_contract="review_report",
            review_kind=review_kind,
            quality_signal=None,
            reviewed_artifact_id=artifact.id if artifact is not None else None,
            reviewed_artifact_version_id=version.id if version is not None else None,
            source_hash=bundle.source_hash,
            dedupe_key=dedupe_key,
            output_payload=None,
            validation_status=None,
            validation_errors=None,
            repair_attempts=0,
        )
        self.session.add(agent_session)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.REVIEW_REQUESTED,
            summary=f"Review {review_kind} requested.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "review_agent_session_id": agent_session.id,
                "context_pack_id": context_pack.id,
                "review_kind": review_kind,
                "reviewed_artifact_id": artifact.id if artifact is not None else None,
                "reviewed_artifact_version_id": version.id if version is not None else None,
            },
        )
        if artifact is not None and version is not None:
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact",
                source_id=artifact.id,
                event_type=EventType.ARTIFACT_REVIEW_REQUESTED,
                summary=f"Artifact review requested for {artifact.artifact_key}.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "review_agent_session_id": agent_session.id,
                    "artifact_id": artifact.id,
                    "artifact_version_id": version.id,
                    "context_pack_id": context_pack.id,
                },
            )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_STARTED,
            summary=f"Review Supervisor session started for {review_kind}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack.id,
                "agent_id": review_agent.id,
                "role": "review_supervisor",
                "output_contract": "review_report",
                "review_kind": review_kind,
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.REVIEW_STARTED,
            summary=f"Review {review_kind} started.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "review_agent_session_id": agent_session.id,
                "review_kind": review_kind,
            },
        )

        if artifact is not None and (
            review_kind == "v1_artifact_readiness_review"
            or str(getattr(artifact, "artifact_family", "") or "") == "v1"
        ):
            prompt_name = "v1_artifact_readiness_review.md"
        else:
            prompt_name = "artifact_quality_review.md" if artifact is not None else "cross_artifact_consistency_review.md"
        prompt_path = self.repo_root / "packages" / "prompts" / "review" / prompt_name
        system_prompt = prompt_path.read_text(encoding="utf-8")
        try:
            response = self.model_router.chat_for_agent(
                run_id=run.id,
                goal_id=goal.id,
                workflow_action_id=workflow_action.id,
                work_session_id=None,
                context_pack_id=context_pack.id,
                agent_id=review_agent.id,
                agent_session_id=agent_session.id,
                role="review_supervisor",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": (
                            "Review the provided sources and return only strict JSON matching the review_report contract.\n\n"
                            f"Context pack:\n{context_pack.content}"
                        ),
                    },
                ],
                response_format=self.validator.response_format_for_contract("review_report"),
                plugins=[{"id": "response-healing"}],
                structured_outputs=True,
            )
            validation = self.validator.validate(contract_name="review_report", raw_output=response.content)
            if not validation.valid or validation.payload is None:
                salvaged = self.validator.salvage_text_output(
                    contract_name="review_report",
                    agent_role="review_supervisor",
                    task=f"Run review {review_kind}",
                    raw_output=response.content,
                )
                if salvaged is None or not salvaged.valid or salvaged.payload is None:
                    raise RuntimeError(f"Review {review_kind} failed validation.")
                validation = salvaged
        except Exception as exc:
            self._mark_failed_session(
                run=run,
                goal=goal,
                workflow_action=workflow_action,
                agent_session=agent_session,
                agent_id=review_agent.id,
                error_payload={"message": str(exc), "error_type": exc.__class__.__name__},
            )
            raise

        report = dict(validation.payload)
        report["review_kind"] = review_kind
        report["reviewed_sources"] = bundle.source_ref_payloads()
        report["quality_signals"] = normalize_quality_signals(report)
        normalized_revision_requests = normalize_revision_requests(report)
        report["artifact_revision_requests"] = (
            normalized_revision_requests
            if normalized_revision_requests
            else self.revision_planner.revision_requests_from_review(report)
        )
        report["needs_discussion"] = bool(report.get("needs_discussion")) or bool(report.get("contradictions"))
        report["needs_arbitration"] = bool(report.get("needs_arbitration")) or report.get("overall_signal") in {
            "needs_arbitration",
            "blocked",
        }

        agent_session.status = AgentSessionStatus.COMPLETED
        agent_session.completed_at = now_utc()
        agent_session.summary = str(report.get("final_recommendation") or report.get("rationale") or "")[:1000]
        agent_session.output_payload = report
        agent_session.validation_status = ValidationStatus.VALID
        agent_session.validation_errors = []
        agent_session.quality_signal = str(report.get("overall_signal") or "minor_issues")
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_OUTPUT_VALIDATED,
            summary=f"Review report validated for {review_kind}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack.id,
                "review_kind": review_kind,
                "quality_signal": agent_session.quality_signal,
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.REVIEW_REPORT_CREATED,
            summary=f"Review report created for {review_kind}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "review_agent_session_id": agent_session.id,
                "context_pack_id": context_pack.id,
                "review_kind": review_kind,
                "model_call_id": response.model_call_id,
                "quality_signal": agent_session.quality_signal,
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.QUALITY_SIGNAL_RECORDED,
            summary=f"Quality signal {agent_session.quality_signal} recorded for {review_kind}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "review_agent_session_id": agent_session.id,
                "quality_signal": agent_session.quality_signal,
                "quality_signals": report.get("quality_signals", []),
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_COMPLETED,
            summary=f"Review Supervisor session completed for {review_kind}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack.id,
                "review_kind": review_kind,
                "model_call_id": response.model_call_id,
            },
        )
        if artifact is not None and version is not None:
            self.event_store.append_event(
                run_id=run.id,
                source_type="artifact",
                source_id=artifact.id,
                event_type=EventType.ARTIFACT_REVIEW_COMPLETED,
                summary=f"Artifact review completed for {artifact.artifact_key}.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "review_agent_session_id": agent_session.id,
                    "artifact_id": artifact.id,
                    "artifact_version_id": version.id,
                    "context_pack_id": context_pack.id,
                    "model_call_id": response.model_call_id,
                    "overall_signal": report.get("overall_signal"),
                },
            )
        self._create_review_role_snapshot(
            run=run,
            goal=goal,
            review_agent_session_id=agent_session.id,
            context_pack_id=context_pack.id,
            report=report,
        )
        self._create_phase05_triggers(
            run=run,
            goal=goal,
            workflow_action=workflow_action,
            review_agent_session_id=agent_session.id,
            review_kind=review_kind,
            review_report=report,
        )
        return ReviewExecutionResult(
            report=report,
            agent_session_id=agent_session.id,
            context_pack_id=context_pack.id,
            model_call_id=response.model_call_id,
            dedupe_key=dedupe_key,
            source_hash=bundle.source_hash,
        )

    def _existing_review_session(self, dedupe_key: str) -> AgentSession | None:
        return self.session.scalar(
            select(AgentSession).where(
                AgentSession.output_contract == "review_report",
                AgentSession.dedupe_key == dedupe_key,
                AgentSession.status == AgentSessionStatus.COMPLETED,
            )
        )

    def _create_phase05_triggers(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        review_agent_session_id: str,
        review_kind: str,
        review_report: dict[str, Any],
    ) -> None:
        contradictions = [str(item).strip() for item in review_report.get("contradictions", []) if str(item).strip()]
        if contradictions:
            self._create_trigger_if_missing(
                run_id=run.id,
                trigger_type=TriggerType.CONTRADICTION_DETECTED,
                source_type="agent_session",
                source_id=review_agent_session_id,
                dedupe_key=stable_hash({"review": review_agent_session_id, "contradictions": contradictions}),
                reason=f"Review {review_kind} detected contradictions.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "review_agent_session_id": review_agent_session_id,
                    "review_kind": review_kind,
                    "contradictions": contradictions,
                    "needs_discussion": bool(review_report.get("needs_discussion")),
                    "needs_arbitration": bool(review_report.get("needs_arbitration")),
                },
            )
            self.event_store.append_event(
                run_id=run.id,
                source_type="agent_session",
                source_id=review_agent_session_id,
                event_type=EventType.CONTRADICTION_DETECTED,
                summary=f"Review {review_kind} surfaced contradictions.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "review_agent_session_id": review_agent_session_id,
                    "contradictions": contradictions,
                },
            )
        if review_report.get("artifact_revision_requests"):
            self._create_trigger_if_missing(
                run_id=run.id,
                trigger_type=TriggerType.ARTIFACT_NEEDS_REVISION,
                source_type="agent_session",
                source_id=review_agent_session_id,
                dedupe_key=stable_hash({"review": review_agent_session_id, "revision": review_report.get("artifact_revision_requests", [])}),
                reason=f"Review {review_kind} requested artifact revision.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "review_agent_session_id": review_agent_session_id,
                    "review_kind": review_kind,
                    "artifact_revision_requests": review_report.get("artifact_revision_requests", []),
                },
            )
        if review_report.get("needs_arbitration") or review_report.get("overall_signal") in {"needs_arbitration", "blocked"}:
            self._create_trigger_if_missing(
                run_id=run.id,
                trigger_type=TriggerType.DECISION_NEEDS_ARBITRATION,
                source_type="agent_session",
                source_id=review_agent_session_id,
                dedupe_key=stable_hash({"review": review_agent_session_id, "questions": review_report.get("decision_questions", [])}),
                reason=f"Review {review_kind} requested decision arbitration.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "review_agent_session_id": review_agent_session_id,
                    "review_kind": review_kind,
                    "decision_questions": review_report.get("decision_questions", []),
                    "artifact_revision_requests": review_report.get("artifact_revision_requests", []),
                },
            )

    def _create_trigger_if_missing(
        self,
        *,
        run_id: str,
        trigger_type: TriggerType,
        source_type: str,
        source_id: str,
        dedupe_key: str,
        reason: str,
        payload: dict[str, Any],
    ) -> Trigger | None:
        existing = self.session.scalar(
            select(Trigger).where(
                Trigger.run_id == run_id,
                Trigger.trigger_type == trigger_type,
                Trigger.source_type == source_type,
                Trigger.source_id == source_id,
                Trigger.dedupe_key == dedupe_key,
            )
        )
        if existing is not None:
            return None
        trigger = Trigger(
            run_id=run_id,
            source_event_id=None,
            trigger_type=trigger_type,
            source_type=source_type,
            source_id=source_id,
            dedupe_key=dedupe_key,
            status=TriggerStatus.OPEN,
            reason=reason,
            payload=payload,
        )
        self.session.add(trigger)
        self.session.flush()
        self.event_store.append_event(
            run_id=run_id,
            source_type="trigger",
            source_id=trigger.id,
            event_type=EventType.TRIGGER_CREATED,
            summary=reason,
            payload={
                "trigger_id": trigger.id,
                "trigger_type": trigger_type.value,
                "source_type": source_type,
                "source_id": source_id,
                "dedupe_key": dedupe_key,
            },
        )
        return trigger

    def _mark_failed_session(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        agent_session: AgentSession,
        agent_id: str,
        error_payload: dict[str, Any],
    ) -> None:
        agent_session.status = AgentSessionStatus.FAILED
        agent_session.completed_at = now_utc()
        agent_session.summary = str(error_payload.get("message") or error_payload)
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_FAILED,
            summary="Review Supervisor session failed.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "agent_session_id": agent_session.id,
                "context_pack_id": agent_session.context_pack_id,
                "agent_id": agent_id,
                "role": "review_supervisor",
                "error": error_payload,
            },
        )
        if goal.status == GoalStatus.NEEDS_REVIEW:
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.NEEDS_ARBITRATION,
                reason="review execution failed",
                changed_by="review.supervisor",
            )

    def _create_review_role_snapshot(
        self,
        *,
        run: Run,
        goal: Goal,
        review_agent_session_id: str,
        context_pack_id: str,
        report: dict[str, Any],
    ) -> None:
        previous_snapshot = self.session.scalar(
            select(RoleSnapshot)
            .where(RoleSnapshot.run_id == run.id, RoleSnapshot.role == RoleSnapshotRole.REVIEW_SUPERVISOR)
            .order_by(RoleSnapshot.created_at.desc(), RoleSnapshot.id.desc())
        )
        snapshot_content = {
            "direction": report.get("final_recommendation"),
            "decisions_validated": [],
            "decisions_proposed": report.get("decision_questions", []),
            "constraints": goal.validation_criteria,
            "open_questions": report.get("missing_elements", []),
            "blockers": report.get("contradictions", []),
            "quality_signal": report.get("overall_signal"),
            "references": {
                "context_pack_id": context_pack_id,
                "review_agent_session_id": review_agent_session_id,
            },
            "obsolete_context_to_ignore": [],
        }
        source_hash = stable_hash(snapshot_content)
        if previous_snapshot is not None:
            previous_snapshot.is_current = False
            previous_snapshot.superseded_at = now_utc()
            self.event_store.append_event(
                run_id=run.id,
                source_type="role_snapshot",
                source_id=previous_snapshot.id,
                event_type=EventType.ROLE_SNAPSHOT_SUPERSEDED,
                summary="Review Supervisor role snapshot superseded.",
                payload={"role_snapshot_id": previous_snapshot.id, "role": RoleSnapshotRole.REVIEW_SUPERVISOR.value},
            )
        snapshot = RoleSnapshot(
            run_id=run.id,
            role=RoleSnapshotRole.REVIEW_SUPERVISOR,
            content=snapshot_content,
            source_refs=[],
            source_hash=source_hash,
            contract_version="phase07.v1",
            is_current=True,
            token_estimate=max(1, len(str(report)) // 4),
            supersedes_snapshot_id=previous_snapshot.id if previous_snapshot is not None else None,
        )
        self.session.add(snapshot)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="role_snapshot",
            source_id=snapshot.id,
            event_type=EventType.ROLE_SNAPSHOT_CREATED,
            summary="Review Supervisor role snapshot created.",
            payload={
                "goal_id": goal.id,
                "role_snapshot_id": snapshot.id,
                "role": RoleSnapshotRole.REVIEW_SUPERVISOR.value,
                "review_agent_session_id": review_agent_session_id,
            },
        )

    def _require_agent(self, role: str) -> Agent:
        agent = self.session.scalar(select(Agent).where(Agent.slug == role))
        if agent is None:
            raise RuntimeError(f"Agent {role} must exist before Phase 05 review execution.")
        return agent
