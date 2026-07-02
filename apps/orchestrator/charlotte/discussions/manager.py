from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.context.broker import ContextBroker
from charlotte.contracts.validation import OutputContractValidator
from charlotte.discussions.protocols import DiscussionSummary
from charlotte.discussions.repositories import DiscussionRepository, DiscussionRoundRepository
from charlotte.discussions.rounds import MAX_DISCUSSION_ROUNDS, bounded_round_sequence
from charlotte.llm.model_router import ModelRouter
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    AgentSessionStatus,
    Discussion,
    DiscussionRound,
    EventType,
    Goal,
    Run,
    Trigger,
    TriggerStatus,
    TriggerType,
    ValidationStatus,
    WorkflowAction,
)
from charlotte.review.revision_planner import RevisionPlanner
from charlotte.review.source_resolver import ReviewSourceBundle
from charlotte.artifacts.idempotency import stable_hash


def now_utc() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class DiscussionExecutionResult:
    discussion_id: str
    summary: dict[str, Any]
    context_pack_id: str
    round_ids: list[str]
    agent_session_ids: list[str]
    reused: bool = False


class DiscussionManager:
    def __init__(
        self,
        *,
        session: Session,
        event_store: EventStore,
        context_broker: ContextBroker,
        model_router: ModelRouter,
        validator: OutputContractValidator | None = None,
        repo_root: Path | None = None,
        discussion_repository: DiscussionRepository | None = None,
        round_repository: DiscussionRoundRepository | None = None,
        revision_planner: RevisionPlanner | None = None,
    ) -> None:
        self.session = session
        self.event_store = event_store
        self.context_broker = context_broker
        self.model_router = model_router
        self.validator = validator or OutputContractValidator()
        self.repo_root = repo_root or Path.cwd()
        self.discussion_repository = discussion_repository or DiscussionRepository(session)
        self.round_repository = round_repository or DiscussionRoundRepository(session)
        self.revision_planner = revision_planner or RevisionPlanner()

    def run_discussion(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        objective: str,
        participants: list[str],
        source_bundle: ReviewSourceBundle | None,
        source_payload: dict[str, Any],
        max_rounds: int = MAX_DISCUSSION_ROUNDS,
        budget_tokens: int | None = None,
        force_retry: bool = False,
    ) -> DiscussionExecutionResult:
        facilitator = self._require_agent("project_director")
        source_hash = stable_hash(source_payload)
        dedupe_key = stable_hash(
            {
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "discussion_objective": objective,
                "source_hash": source_hash,
            }
        )
        if not force_retry:
            existing = self.discussion_repository.find_equivalent(workflow_action_id=workflow_action.id, dedupe_key=dedupe_key)
            if existing is not None and existing.status == "completed" and existing.summary:
                return DiscussionExecutionResult(
                    discussion_id=existing.id,
                    summary=dict(existing.summary or {}),
                    context_pack_id="",
                    round_ids=[round_item.id for round_item in existing.rounds],
                    agent_session_ids=[],
                    reused=True,
                )

        source_refs = list(source_payload.get("source_refs") or [])
        if source_bundle is not None:
            source_refs = source_bundle.source_ref_payloads()
        context_payload = {
            "schema_name": "context_pack",
            "schema_version": "phase05.v1",
            "contract_version": "1.0",
            "type": "discussion",
            "objective": objective,
            "participants": participants,
            "goal": {
                "id": goal.id,
                "title": goal.title,
                "description": goal.description,
            },
            "source_payload": source_payload,
            "source_refs": source_refs,
            "prior_reviews": source_payload.get("prior_reviews") or [],
        }
        context_pack = self.context_broker.build_custom_context_pack(
            run=run,
            goal=goal,
            agent_id=facilitator.id,
            context_type="discussion",
            input_sources=[
                f"{item.get('source_type')}:{item.get('source_id')}"
                for item in source_refs
                if isinstance(item, dict) and item.get("source_type") and item.get("source_id")
            ],
            payload=context_payload,
        )
        discussion = Discussion(
            run_id=run.id,
            goal_id=goal.id,
            trigger_id=workflow_action.trigger_id,
            workflow_action_id=workflow_action.id,
            title=f"Discussion for {goal.title}",
            objective=objective,
            status="running",
            participants=participants,
            budget_tokens=budget_tokens,
            max_rounds=max(1, min(MAX_DISCUSSION_ROUNDS, max_rounds)),
            rounds_completed=0,
            summary=None,
            decision_output=None,
            source_refs=source_refs,
            dedupe_key=dedupe_key,
            started_at=now_utc(),
        )
        self.session.add(discussion)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="discussion",
            source_id=discussion.id,
            event_type=EventType.DISCUSSION_REQUESTED,
            summary=f"Discussion requested for goal {goal.title}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "discussion_id": discussion.id,
                "objective": objective,
                "participants": participants,
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="discussion",
            source_id=discussion.id,
            event_type=EventType.DISCUSSION_STARTED,
            summary=f"Discussion started for {goal.title}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "discussion_id": discussion.id,
                "context_pack_id": context_pack.id,
            },
        )

        round_ids: list[str] = []
        agent_session_ids: list[str] = []
        prior_round_payloads: list[dict[str, Any]] = []
        for round_number, round_type in enumerate(bounded_round_sequence(discussion.max_rounds), start=1):
            if round_type == "summary":
                summary_round, agent_session_id, summary_payload = self._run_summary_round(
                    run=run,
                    goal=goal,
                    workflow_action=workflow_action,
                    discussion=discussion,
                    facilitator=facilitator,
                    context_pack_id=context_pack.id,
                    objective=objective,
                    participants=participants,
                    prior_round_payloads=prior_round_payloads,
                    round_number=round_number,
                )
                discussion.summary = summary_payload
                discussion.decision_output = {
                    "decisions_recommended": summary_payload.get("decisions_recommended", []),
                }
                round_ids.append(summary_round.id)
                agent_session_ids.append(agent_session_id)
                break

            discussion_round, agent_session_id, round_payload = self._run_regular_round(
                run=run,
                goal=goal,
                workflow_action=workflow_action,
                discussion=discussion,
                facilitator=facilitator,
                context_pack_id=context_pack.id,
                objective=objective,
                participants=participants,
                prior_round_payloads=prior_round_payloads,
                round_number=round_number,
                round_type=round_type,
            )
            prior_round_payloads.append(round_payload)
            round_ids.append(discussion_round.id)
            agent_session_ids.append(agent_session_id)

        discussion.rounds_completed = len(round_ids)
        discussion.status = "completed"
        discussion.ended_at = now_utc()
        self.event_store.append_event(
            run_id=run.id,
            source_type="discussion",
            source_id=discussion.id,
            event_type=EventType.DISCUSSION_COMPLETED,
            summary=f"Discussion completed for {goal.title}.",
            payload={
                "goal_id": goal.id,
                "workflow_action_id": workflow_action.id,
                "discussion_id": discussion.id,
                "rounds_completed": discussion.rounds_completed,
                "summary": discussion.summary,
            },
        )
        summary = DiscussionSummary.model_validate(discussion.summary or {}).model_dump(mode="json")
        if summary.get("arbitration_required"):
            self._create_trigger_if_missing(
                run_id=run.id,
                trigger_type=TriggerType.DECISION_NEEDS_ARBITRATION,
                source_type="discussion",
                source_id=discussion.id,
                dedupe_key=stable_hash({"discussion_id": discussion.id, "arbitration_required": True}),
                reason=f"Discussion {discussion.id} requested arbitration.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "discussion_id": discussion.id,
                    "discussion_summary": summary,
                },
            )
        if summary.get("artifact_revision_recommended"):
            self._create_trigger_if_missing(
                run_id=run.id,
                trigger_type=TriggerType.ARTIFACT_NEEDS_REVISION,
                source_type="discussion",
                source_id=discussion.id,
                dedupe_key=stable_hash({"discussion_id": discussion.id, "artifact_revision_recommended": True}),
                reason=f"Discussion {discussion.id} requested artifact revision.",
                payload={
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action.id,
                    "discussion_id": discussion.id,
                    "artifact_revision_requests": summary.get("artifact_revision_requests", []),
                },
            )
        return DiscussionExecutionResult(
            discussion_id=discussion.id,
            summary=summary,
            context_pack_id=context_pack.id,
            round_ids=round_ids,
            agent_session_ids=agent_session_ids,
        )

    def _run_regular_round(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        discussion: Discussion,
        facilitator: Agent,
        context_pack_id: str,
        objective: str,
        participants: list[str],
        prior_round_payloads: list[dict[str, Any]],
        round_number: int,
        round_type: str,
    ) -> tuple[DiscussionRound, str, dict[str, Any]]:
        prompt_path = self.repo_root / "packages" / "prompts" / "discussions" / f"round_{round_type}.md"
        system_prompt = prompt_path.read_text(encoding="utf-8")
        round_record = DiscussionRound(
            discussion_id=discussion.id,
            round_number=round_number,
            round_type=round_type,
            status="running",
            facilitator_role="project_director",
            payload={},
            messages=[],
            source_agent_session_ids=[],
            source_model_call_ids=[],
            source_refs=discussion.source_refs,
            started_at=now_utc(),
        )
        self.session.add(round_record)
        self.session.flush()
        agent_session = AgentSession(
            run_id=run.id,
            agent_id=facilitator.id,
            workflow_action_id=workflow_action.id,
            work_session_id=None,
            context_pack_id=context_pack_id,
            status=AgentSessionStatus.RUNNING,
            started_at=now_utc(),
            output_contract="discussion_round",
            source_hash=stable_hash({"discussion_id": discussion.id, "round_number": round_number}),
            dedupe_key=stable_hash({"discussion_id": discussion.id, "round_type": round_type}),
            output_payload=None,
            validation_status=None,
            validation_errors=None,
            repair_attempts=0,
        )
        self.session.add(agent_session)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="discussion_round",
            source_id=round_record.id,
            event_type=EventType.DISCUSSION_ROUND_STARTED,
            summary=f"Discussion round {round_type} started.",
            payload={
                "discussion_id": discussion.id,
                "discussion_round_id": round_record.id,
                "workflow_action_id": workflow_action.id,
                "agent_session_id": agent_session.id,
                "round_number": round_number,
                "round_type": round_type,
            },
        )
        response = self.model_router.chat_for_agent(
            run_id=run.id,
            goal_id=goal.id,
            workflow_action_id=workflow_action.id,
            work_session_id=None,
            context_pack_id=context_pack_id,
            agent_id=facilitator.id,
            agent_session_id=agent_session.id,
            role="project_director",
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        f"Objective: {objective}\n"
                        f"Participants: {participants}\n"
                        f"Prior rounds: {prior_round_payloads}\n"
                        f"Source refs: {discussion.source_refs}\n"
                        "Return only strict JSON matching the discussion_round contract."
                    ),
                },
            ],
            response_format=self.validator.response_format_for_contract("discussion_round"),
            plugins=[{"id": "response-healing"}],
            structured_outputs=True,
        )
        validation = self.validator.validate(contract_name="discussion_round", raw_output=response.content)
        if not validation.valid or validation.payload is None:
            salvaged = self.validator.salvage_text_output(
                contract_name="discussion_round",
                agent_role="project_director",
                task=f"Discussion round {round_type}",
                raw_output=response.content,
            )
            if salvaged is None or not salvaged.valid or salvaged.payload is None:
                raise RuntimeError(f"Discussion round {round_type} failed validation.")
            validation = salvaged
        payload = dict(validation.payload)
        payload["round_number"] = round_number
        payload["round_type"] = round_type
        payload["participants"] = participants
        round_record.status = "completed"
        round_record.completed_at = now_utc()
        round_record.payload = payload
        round_record.messages = payload.get("messages", [])
        round_record.summary = str(payload.get("recommendation") or "")[:1200] or None
        round_record.source_agent_session_ids = [agent_session.id]
        round_record.source_model_call_ids = [response.model_call_id]
        agent_session.status = AgentSessionStatus.COMPLETED
        agent_session.completed_at = now_utc()
        agent_session.summary = str(payload.get("recommendation") or "")[:1000]
        agent_session.output_payload = payload
        agent_session.validation_status = ValidationStatus.VALID
        agent_session.validation_errors = []
        self.event_store.append_event(
            run_id=run.id,
            source_type="discussion_round",
            source_id=round_record.id,
            event_type=EventType.DISCUSSION_ROUND_COMPLETED,
            summary=f"Discussion round {round_type} completed.",
            payload={
                "discussion_id": discussion.id,
                "discussion_round_id": round_record.id,
                "workflow_action_id": workflow_action.id,
                "agent_session_id": agent_session.id,
                "model_call_id": response.model_call_id,
                "round_number": round_number,
                "round_type": round_type,
            },
        )
        return round_record, agent_session.id, payload

    def _run_summary_round(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action: WorkflowAction,
        discussion: Discussion,
        facilitator: Agent,
        context_pack_id: str,
        objective: str,
        participants: list[str],
        prior_round_payloads: list[dict[str, Any]],
        round_number: int,
    ) -> tuple[DiscussionRound, str, dict[str, Any]]:
        prompt_path = self.repo_root / "packages" / "prompts" / "discussions" / "discussion_summary.md"
        system_prompt = prompt_path.read_text(encoding="utf-8")
        round_record = DiscussionRound(
            discussion_id=discussion.id,
            round_number=round_number,
            round_type="summary",
            status="running",
            facilitator_role="project_director",
            payload={},
            messages=[],
            source_agent_session_ids=[],
            source_model_call_ids=[],
            source_refs=discussion.source_refs,
            started_at=now_utc(),
        )
        self.session.add(round_record)
        self.session.flush()
        agent_session = AgentSession(
            run_id=run.id,
            agent_id=facilitator.id,
            workflow_action_id=workflow_action.id,
            work_session_id=None,
            context_pack_id=context_pack_id,
            status=AgentSessionStatus.RUNNING,
            started_at=now_utc(),
            output_contract="discussion_summary",
            source_hash=stable_hash({"discussion_id": discussion.id, "summary": True}),
            dedupe_key=stable_hash({"discussion_id": discussion.id, "round_type": "summary"}),
            output_payload=None,
            validation_status=None,
            validation_errors=None,
            repair_attempts=0,
        )
        self.session.add(agent_session)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="discussion_round",
            source_id=round_record.id,
            event_type=EventType.DISCUSSION_ROUND_STARTED,
            summary="Discussion summary round started.",
            payload={
                "discussion_id": discussion.id,
                "discussion_round_id": round_record.id,
                "workflow_action_id": workflow_action.id,
                "agent_session_id": agent_session.id,
                "round_number": round_number,
                "round_type": "summary",
            },
        )
        response = self.model_router.chat_for_agent(
            run_id=run.id,
            goal_id=goal.id,
            workflow_action_id=workflow_action.id,
            work_session_id=None,
            context_pack_id=context_pack_id,
            agent_id=facilitator.id,
            agent_session_id=agent_session.id,
            role="project_director",
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        f"Objective: {objective}\n"
                        f"Participants: {participants}\n"
                        f"Prior rounds: {prior_round_payloads}\n"
                        f"Source refs: {discussion.source_refs}\n"
                        "Return only strict JSON matching the discussion_summary contract."
                    ),
                },
            ],
            response_format=self.validator.response_format_for_contract("discussion_summary"),
            plugins=[{"id": "response-healing"}],
            structured_outputs=True,
        )
        validation = self.validator.validate(contract_name="discussion_summary", raw_output=response.content)
        if not validation.valid or validation.payload is None:
            salvaged = self.validator.salvage_text_output(
                contract_name="discussion_summary",
                agent_role="project_director",
                task="Discussion summary round",
                raw_output=response.content,
            )
            if salvaged is None or not salvaged.valid or salvaged.payload is None:
                raise RuntimeError("Discussion summary failed validation.")
            validation = salvaged
        payload = dict(validation.payload)
        payload["objective"] = objective
        payload["participants"] = participants
        payload["rounds_completed"] = round_number
        round_record.status = "completed"
        round_record.completed_at = now_utc()
        round_record.payload = payload
        round_record.messages = []
        round_record.summary = str(payload.get("decisions_recommended") or payload.get("open_questions") or "")[:1200] or None
        round_record.source_agent_session_ids = [agent_session.id]
        round_record.source_model_call_ids = [response.model_call_id]
        agent_session.status = AgentSessionStatus.COMPLETED
        agent_session.completed_at = now_utc()
        agent_session.summary = str(payload.get("decisions_recommended") or payload.get("open_questions") or "")[:1000]
        agent_session.output_payload = payload
        agent_session.validation_status = ValidationStatus.VALID
        agent_session.validation_errors = []
        self.event_store.append_event(
            run_id=run.id,
            source_type="discussion_round",
            source_id=round_record.id,
            event_type=EventType.DISCUSSION_ROUND_COMPLETED,
            summary="Discussion summary round completed.",
            payload={
                "discussion_id": discussion.id,
                "discussion_round_id": round_record.id,
                "workflow_action_id": workflow_action.id,
                "agent_session_id": agent_session.id,
                "model_call_id": response.model_call_id,
                "round_number": round_number,
                "round_type": "summary",
            },
        )
        return round_record, agent_session.id, payload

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
            raise RuntimeError(f"Agent {role} must exist before discussion execution.")
        return agent
