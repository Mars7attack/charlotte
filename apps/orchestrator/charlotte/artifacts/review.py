from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import ArtifactTypeSpec
from charlotte.context.broker import ContextBroker
from charlotte.contracts.validation import OutputContractValidator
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
    Run,
    ValidationStatus,
    WorkflowAction,
)


def now_utc() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class ArtifactReviewResult:
    report: dict[str, Any]
    agent_session_id: str
    context_pack_id: str
    model_call_id: str | None


class ArtifactReviewService:
    def __init__(
        self,
        *,
        session: Session,
        event_store: EventStore,
        context_broker: ContextBroker,
        model_router: ModelRouter,
        validator: OutputContractValidator | None = None,
        repo_root: Path | None = None,
    ) -> None:
        self.session = session
        self.event_store = event_store
        self.context_broker = context_broker
        self.model_router = model_router
        self.validator = validator or OutputContractValidator()
        self.repo_root = repo_root

    def review_current_artifact(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        artifact: Artifact,
        version: ArtifactVersion,
        spec: ArtifactTypeSpec,
    ) -> ArtifactReviewResult:
        review_agent = self._require_review_agent()
        context_pack = self.context_broker.build_artifact_review_context_pack(
            run=run,
            goal=goal,
            agent_id=review_agent.id,
            artifact=artifact,
            version=version,
            spec=spec,
        )
        prompt_path = (self.repo_root or Path.cwd()) / "packages" / "prompts" / "review" / "artifact_coherence_review.md"
        system_prompt = prompt_path.read_text(encoding="utf-8")
        agent_session = AgentSession(
            run_id=run.id,
            agent_id=review_agent.id,
            work_session_id=None,
            context_pack_id=context_pack.id,
            status=AgentSessionStatus.RUNNING,
            started_at=now_utc(),
            output_contract="review_report",
            validation_status=None,
            validation_errors=None,
            output_payload=None,
            repair_attempts=0,
        )
        self.session.add(agent_session)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact",
            source_id=artifact.id,
            event_type=EventType.ARTIFACT_REVIEW_REQUESTED,
            summary=f"Artifact coherence review requested for {spec.artifact_key}.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": version.id,
                "context_pack_id": context_pack.id,
                "agent_session_id": agent_session.id,
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_STARTED,
            summary="Artifact review supervisor session started.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": version.id,
                "context_pack_id": context_pack.id,
                "agent_session_id": agent_session.id,
                "agent_id": review_agent.id,
                "role": "review_supervisor",
                "output_contract": "review_report",
            },
        )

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
                            "Review the current artifact and its sources. Return only strict JSON matching the review_report contract.\n\n"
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
                    task=f"Review artifact {spec.artifact_key}",
                    raw_output=response.content,
                )
                if salvaged is None or not salvaged.valid or salvaged.payload is None:
                    self._mark_failed_session(
                        run=run,
                        goal=goal,
                        workflow_action=workflow_action,
                        artifact=artifact,
                        version=version,
                        agent_session=agent_session,
                        agent_id=review_agent.id,
                        validation_errors=validation.errors,
                        error_payload={"message": f"Artifact review failed for {spec.artifact_key}."},
                    )
                    raise RuntimeError(f"Artifact review failed for {spec.artifact_key}.")
                validation = salvaged
        except Exception as exc:
            if agent_session.status != AgentSessionStatus.FAILED:
                self._mark_failed_session(
                    run=run,
                    goal=goal,
                    workflow_action=workflow_action,
                    artifact=artifact,
                    version=version,
                    agent_session=agent_session,
                    agent_id=review_agent.id,
                    validation_errors=None,
                    error_payload={"message": str(exc), "error_type": exc.__class__.__name__},
                )
            raise

        agent_session.status = AgentSessionStatus.COMPLETED
        agent_session.completed_at = now_utc()
        agent_session.summary = str(validation.payload.get("final_recommendation") or validation.payload.get("rationale") or "")[:1000]
        agent_session.output_payload = validation.payload
        agent_session.validation_status = ValidationStatus.VALID
        agent_session.validation_errors = []
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_OUTPUT_VALIDATED,
            summary="Artifact review report validated.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": version.id,
                "context_pack_id": context_pack.id,
                "agent_session_id": agent_session.id,
                "agent_id": review_agent.id,
                "role": "review_supervisor",
                "output_contract": "review_report",
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.REVIEW_REPORT_CREATED,
            summary="Artifact coherence review report created.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": version.id,
                "context_pack_id": context_pack.id,
                "agent_session_id": agent_session.id,
                "agent_id": review_agent.id,
                "role": "review_supervisor",
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_COMPLETED,
            summary="Artifact review supervisor session completed.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": version.id,
                "context_pack_id": context_pack.id,
                "agent_session_id": agent_session.id,
                "agent_id": review_agent.id,
                "role": "review_supervisor",
                "output_contract": "review_report",
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact",
            source_id=artifact.id,
            event_type=EventType.ARTIFACT_REVIEW_COMPLETED,
            summary=f"Artifact coherence review completed for {spec.artifact_key}.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": version.id,
                "context_pack_id": context_pack.id,
                "agent_session_id": agent_session.id,
                "model_call_id": response.model_call_id,
                "overall_signal": validation.payload.get("overall_signal"),
            },
        )
        return ArtifactReviewResult(
            report=validation.payload,
            agent_session_id=agent_session.id,
            context_pack_id=context_pack.id,
            model_call_id=response.model_call_id,
        )

    def _mark_failed_session(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        artifact: Artifact,
        version: ArtifactVersion,
        agent_session: AgentSession,
        agent_id: str,
        validation_errors: list[dict[str, Any]] | None,
        error_payload: dict[str, Any],
    ) -> None:
        agent_session.status = AgentSessionStatus.FAILED
        agent_session.completed_at = now_utc()
        agent_session.summary = str(error_payload.get("message") or error_payload)
        if validation_errors is not None:
            agent_session.validation_status = ValidationStatus.INVALID
            agent_session.validation_errors = validation_errors
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_FAILED,
            summary="Artifact review supervisor session failed.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": version.id,
                "context_pack_id": agent_session.context_pack_id,
                "agent_session_id": agent_session.id,
                "agent_id": agent_id,
                "role": "review_supervisor",
                "error": error_payload,
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact",
            source_id=artifact.id,
            event_type=EventType.ARTIFACT_REVIEW_COMPLETED,
            summary="Artifact coherence review failed.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "artifact_id": artifact.id,
                "artifact_version_id": version.id,
                "context_pack_id": agent_session.context_pack_id,
                "agent_session_id": agent_session.id,
                "validation_errors": validation_errors,
                "error": error_payload,
            },
        )

    def _require_review_agent(self) -> Agent:
        agent = self.session.scalar(select(Agent).where(Agent.slug == "review_supervisor"))
        if agent is None:
            raise RuntimeError("Review Supervisor agent must exist before artifact review.")
        return agent
