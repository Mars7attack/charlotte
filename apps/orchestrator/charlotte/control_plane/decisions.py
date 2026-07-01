from __future__ import annotations

from typing import Any

from charlotte.persistence.models import DecisionType, Goal


def decision_type_for_goal(goal: Goal | None) -> DecisionType:
    if goal is None:
        return DecisionType.WORKFLOW
    phase03 = goal.validation_criteria.get("phase03")
    if isinstance(phase03, dict):
        domain = str(phase03.get("domain") or "").strip()
        if domain == "product":
            return DecisionType.PRODUCT
        if domain == "cto":
            return DecisionType.TECHNICAL
    if "tech" in goal.title.lower() or "architecture" in goal.title.lower():
        return DecisionType.TECHNICAL
    return DecisionType.WORKFLOW


def build_decision_payload(*, goal: Goal | None, rationale: str) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "risks": ["control-plane escalation pending arbitration"],
    }
    if goal is not None:
        payload["impacted_goals"] = [goal.id]
        payload["goal_status"] = goal.status.value
        payload["goal_title"] = goal.title
    payload["rationale"] = rationale
    return payload
