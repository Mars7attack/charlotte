from __future__ import annotations

from typing import Any

from charlotte.persistence.models import DecisionType, Goal


def decision_type_for_goal(goal: Goal | None) -> DecisionType:
    if goal is None:
        return DecisionType.WORKFLOW
    if "tech" in goal.title.lower() or "architecture" in goal.title.lower():
        return DecisionType.TECHNICAL
    return DecisionType.WORKFLOW


def build_decision_payload(*, goal: Goal | None, rationale: str) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "risks": ["phase_02_placeholder"],
        "phase_02_placeholder": True,
    }
    if goal is not None:
        payload["impacted_goals"] = [goal.id]
        payload["goal_status"] = goal.status.value
    payload["rationale"] = rationale
    return payload
