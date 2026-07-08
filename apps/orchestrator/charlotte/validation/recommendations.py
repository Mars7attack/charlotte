from __future__ import annotations

from typing import Any

from charlotte.validation.checks import enum_value


def review_recommendation_for_goal(goal: Any) -> dict[str, Any] | None:
    status = enum_value(goal.status)
    if status != "needs_review":
        return None
    return {
        "source_type": "goal",
        "source_id": goal.id,
        "goal_id": goal.id,
        "title": goal.title,
        "reason": "required_goal_needs_review" if enum_value(goal.priority) == "required" else "goal_needs_review",
    }


def arbitration_recommendation_for_goal(goal: Any) -> dict[str, Any] | None:
    status = enum_value(goal.status)
    if status != "needs_arbitration":
        return None
    return {
        "source_type": "goal",
        "source_id": goal.id,
        "goal_id": goal.id,
        "title": goal.title,
        "reason": "goal_needs_arbitration",
    }


def final_report_review_payload(*, recommendation: str, rationale: str) -> dict[str, str]:
    return {
        "review_kind": "final_report_structural_review",
        "recommendation": recommendation,
        "rationale": rationale,
    }


def project_director_validation_payload(*, decision: str, rationale: str) -> dict[str, str]:
    return {
        "decision": decision,
        "rationale": rationale,
    }
