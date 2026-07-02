from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.arbitration.decision_updates import apply_decision_update
from charlotte.context.broker import ContextBroker
from charlotte.contracts.validation import OutputContractValidator
from charlotte.goals.engine import GoalEngine
from charlotte.llm.model_router import ModelRouter
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    AgentSessionStatus,
    EventType,
    Goal,
    GoalStatus,
    Run,
    Trigger,
    TriggerStatus,
    TriggerType,
    ValidationStatus,
    WorkflowAction,
)
from charlotte.artifacts.idempotency import stable_hash


def now_utc() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class ArbitrationExecutionResult:
    result: dict[str, Any]
    agent_session_id: str
    context_pack_id: str
    model_call_id: str | None
    decision_ids: list[str]
    reused: bool = False


class ProjectDirectorArbitrationService:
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
    ) -> None:
        self.session = session
        self.event_store = event_store
        self.context_broker = context_broker
        self.model_router = model_router
        self.goal_engine = goal_engine
        self.validator = validator or OutputContractValidator()
        self.repo_root = repo_root or Path.cwd()

    def run_arbitration(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        source_payload: dict[str, Any],
        force_retry: bool = False,
    ) -> ArbitrationExecutionResult:
        director = self._require_agent("project_director")
        source_hash = stable_hash(source_payload)
        dedupe_key = stable_hash(
            {
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "source_hash": source_hash,
                "contract_version": "1.0",
            }
        )
        if not force_retry:
            existing = self.session.scalar(
                select(AgentSession).where(
                    AgentSession.output_contract == "arbitration_result",
                    AgentSession.dedupe_key == dedupe_key,
                    AgentSession.status == AgentSessionStatus.COMPLETED,
                )
            )
            if existing is not None and existing.output_payload:
                return ArbitrationExecutionResult(
                    result=dict(existing.output_payload),
                    agent_session_id=existing.id,
                    context_pack_id=existing.context_pack_id or "",
                    model_call_id=None,
                    decision_ids=[],
                    reused=True,
                )

        source_refs = list(source_payload.get("source_refs") or [])
        context_pack = self.context_broker.build_custom_context_pack(
            run=run,
            goal=goal,
            agent_id=director.id,
            context_type="arbitration",
            input_sources=[
                f"{item.get('source_type')}:{item.get('source_id')}"
                for item in source_refs
                if isinstance(item, dict) and item.get("source_type") and item.get("source_id")
            ],
            payload={
                "schema_name": "context_pack",
                "schema_version": "phase05.v1",
                "contract_version": "1.0",
                "type": "arbitration",
                "goal": {"id": goal.id, "title": goal.title, "description": goal.description},
                "source_payload": source_payload,
                "source_refs": source_refs,
            },
        )
        agent_session = AgentSession(
            run_id=run.id,
            agent_id=director.id,
            work_session_id=None,
            workflow_action_id=workflow_action.id,
            context_pack_id=context_pack.id,
            status=AgentSessionStatus.RUNNING,
            started_at=now_utc(),
            output_contract="arbitration_result",
            source_hash=source_hash,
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
            event_type=EventType.DECISION_ARBITRATION_REQUESTED,
            summary=f"Decision arbitration requested for {goal.title}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "arbitration_agent_session_id": agent_session.id,
                "context_pack_id": context_pack.id,
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.DECISION_ARBITRATION_STARTED,
            summary=f"Decision arbitration started for {goal.title}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "arbitration_agent_session_id": agent_session.id,
            },
        )
        prompt_path = self.repo_root / "packages" / "prompts" / "arbitration" / "project_director_arbitration.md"
        system_prompt = prompt_path.read_text(encoding="utf-8")
        try:
            response = self.model_router.chat_for_agent(
                run_id=run.id,
                goal_id=goal.id,
                workflow_action_id=workflow_action.id,
                work_session_id=None,
                context_pack_id=context_pack.id,
                agent_id=director.id,
                agent_session_id=agent_session.id,
                role="project_director",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": (
                            "Arbitrate the pending decision and return only strict JSON matching the arbitration_result contract.\n\n"
                            f"Context pack:\n{context_pack.content}"
                        ),
                    },
                ],
                response_format=self.validator.response_format_for_contract("arbitration_result"),
                plugins=[{"id": "response-healing"}],
                structured_outputs=True,
            )
            validation = self.validator.validate(contract_name="arbitration_result", raw_output=response.content)
            if not validation.valid or validation.payload is None:
                salvaged = self.validator.salvage_text_output(
                    contract_name="arbitration_result",
                    agent_role="project_director",
                    task="Run arbitration",
                    raw_output=response.content,
                )
                if salvaged is None or not salvaged.valid or salvaged.payload is None:
                    raise RuntimeError("Arbitration result failed validation.")
                validation = salvaged
        except Exception as exc:
            agent_session.status = AgentSessionStatus.FAILED
            agent_session.completed_at = now_utc()
            agent_session.summary = str(exc)
            self.event_store.append_event(
                run_id=run.id,
                source_type="agent_session",
                source_id=agent_session.id,
                event_type=EventType.AGENT_SESSION_FAILED,
                summary="Arbitration session failed.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "arbitration_agent_session_id": agent_session.id,
                    "error": {"message": str(exc), "error_type": exc.__class__.__name__},
                },
            )
            raise

        result = dict(validation.payload)
        agent_session.status = AgentSessionStatus.COMPLETED
        agent_session.completed_at = now_utc()
        agent_session.summary = str(result.get("selected_option") or result.get("rationale") or "")[:1000]
        agent_session.output_payload = result
        agent_session.validation_status = ValidationStatus.VALID
        agent_session.validation_errors = []

        updates = list(result.get("decision_updates") or [])
        if not updates:
            updates = [
                {
                    "action": "validate",
                    "title": str(result.get("decision_question") or goal.title)[:180],
                    "description": str(result.get("selected_option") or result.get("rationale") or "Arbitration outcome.")[:2000],
                    "decision_type": "workflow",
                    "rationale": str(result.get("rationale") or "")[:3000],
                    "alternatives_considered": list(result.get("alternatives_considered") or []),
                    "risks": list(result.get("risks") or []),
                    "impacted_artifacts": [],
                    "impacted_goals": [goal.id],
                    "supersedes_decision_id": None,
                }
            ]

        decision_ids: list[str] = []
        for payload in updates:
            decision = apply_decision_update(
                session=self.session,
                event_store=self.event_store,
                run_id=run.id,
                goal_id=goal.id,
                workflow_action_id=workflow_action.id,
                source_arbitration_agent_session_id=agent_session.id,
                owner_agent=director,
                payload=payload,
            )
            decision_ids.append(decision.id)

        for goal_update in result.get("goal_updates_requested", []):
            if not isinstance(goal_update, dict):
                continue
            target_goal_id = str(goal_update.get("goal_id") or goal.id).strip() or goal.id
            status_value = str(goal_update.get("status") or "").strip()
            reason = str(goal_update.get("reason") or "arbitration requested a goal update").strip()
            if status_value:
                self.goal_engine.transition_goal(
                    goal_id=target_goal_id,
                    new_status=GoalStatus(status_value),
                    reason=reason,
                    changed_by="arbitration.project_director",
                )

        if result.get("artifact_revision_requests"):
            self._create_trigger_if_missing(
                run_id=run.id,
                trigger_type=TriggerType.ARTIFACT_NEEDS_REVISION,
                source_type="agent_session",
                source_id=agent_session.id,
                dedupe_key=stable_hash({"arbitration": agent_session.id, "artifact_revision_requests": result.get("artifact_revision_requests")}),
                reason=f"Arbitration {agent_session.id} requested artifact revision.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "arbitration_agent_session_id": agent_session.id,
                    "artifact_revision_requests": result.get("artifact_revision_requests", []),
                },
            )

        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_OUTPUT_VALIDATED,
            summary="Arbitration result validated.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "arbitration_agent_session_id": agent_session.id,
                "decision_ids": decision_ids,
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_COMPLETED,
            summary="Arbitration session completed.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "arbitration_agent_session_id": agent_session.id,
                "decision_ids": decision_ids,
                "model_call_id": response.model_call_id,
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.DECISION_ARBITRATION_COMPLETED,
            summary=f"Decision arbitration completed for {goal.title}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "arbitration_agent_session_id": agent_session.id,
                "decision_ids": decision_ids,
                "artifact_revision_requests": result.get("artifact_revision_requests", []),
                "model_call_id": response.model_call_id,
            },
        )
        return ArbitrationExecutionResult(
            result=result,
            agent_session_id=agent_session.id,
            context_pack_id=context_pack.id,
            model_call_id=response.model_call_id,
            decision_ids=decision_ids,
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

    def _require_agent(self, role: str) -> Agent:
        agent = self.session.scalar(select(Agent).where(Agent.slug == role))
        if agent is None:
            raise RuntimeError(f"Agent {role} must exist before arbitration execution.")
        return agent
