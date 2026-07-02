from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import Agent, Decision, DecisionStatus, DecisionType, EventType


def now_utc() -> datetime:
    return datetime.now(UTC)


def apply_decision_update(
    *,
    session: Session,
    event_store: EventStore,
    run_id: str,
    goal_id: str | None,
    workflow_action_id: str | None,
    source_arbitration_agent_session_id: str,
    owner_agent: Agent,
    payload: dict,
) -> Decision:
    action = str(payload.get("action") or "create").strip()
    decision_id = payload.get("decision_id")

    decision = session.get(Decision, decision_id) if isinstance(decision_id, str) and decision_id else None
    if decision is None:
        decision = Decision(
            run_id=run_id,
            workflow_action_id=workflow_action_id,
            goal_id=goal_id,
            source_agent_session_id=None,
            source_work_session_id=None,
            source_arbitration_agent_session_id=source_arbitration_agent_session_id,
            source_discussion_id=None,
            title=str(payload.get("title") or "Arbitrated decision")[:180],
            description=str(payload.get("description") or payload.get("selected_option") or "Arbitration outcome.")[:2000],
            status=DecisionStatus.PROPOSED,
            decision_type=DecisionType(str(payload.get("decision_type") or "workflow")),
            owner_agent_id=owner_agent.id,
            rationale=str(payload.get("rationale") or "")[:3000],
            alternatives_considered=list(payload.get("alternatives_considered") or []),
            payload={
                "schema_name": "decision_packet",
                "schema_version": "1.0",
                "contract_version": "1.0",
                "owner": owner_agent.role,
                "risks": list(payload.get("risks") or []),
                "impacted_artifacts": list(payload.get("impacted_artifacts") or []),
                "impacted_goals": list(payload.get("impacted_goals") or ([goal_id] if goal_id else [])),
            },
            arbitration_payload=payload,
            supersedes_decision_id=payload.get("supersedes_decision_id"),
        )
        session.add(decision)
        session.flush()

    decision.title = str(payload.get("title") or decision.title)[:180]
    decision.description = str(payload.get("description") or decision.description)[:2000]
    decision.rationale = str(payload.get("rationale") or decision.rationale)[:3000]
    decision.alternatives_considered = list(payload.get("alternatives_considered") or decision.alternatives_considered or [])
    decision.payload = {
        **(decision.payload or {}),
        "risks": list(payload.get("risks") or decision.payload.get("risks") or []),
        "impacted_artifacts": list(payload.get("impacted_artifacts") or decision.payload.get("impacted_artifacts") or []),
        "impacted_goals": list(payload.get("impacted_goals") or decision.payload.get("impacted_goals") or ([goal_id] if goal_id else [])),
    }
    decision.source_arbitration_agent_session_id = source_arbitration_agent_session_id
    decision.arbitration_payload = payload

    event_type = EventType.DECISION_PROPOSED
    if action == "validate":
        decision.status = DecisionStatus.VALIDATED
        decision.validated_at = now_utc()
        event_type = EventType.DECISION_VALIDATED
    elif action == "reject":
        decision.status = DecisionStatus.REJECTED
        event_type = EventType.DECISION_REJECTED
    elif action == "supersede":
        decision.status = DecisionStatus.SUPERSEDED
        event_type = EventType.DECISION_SUPERSEDED
    else:
        decision.status = DecisionStatus.PROPOSED

    event_store.append_event(
        run_id=run_id,
        source_type="decision",
        source_id=decision.id,
        event_type=event_type,
        summary=f"Decision {decision.title} updated via arbitration.",
        payload={
            "decision_id": decision.id,
            "goal_id": goal_id,
            "workflow_action_id": workflow_action_id,
            "source_arbitration_agent_session_id": source_arbitration_agent_session_id,
            "status": decision.status.value,
            "action": action,
        },
    )
    return decision
