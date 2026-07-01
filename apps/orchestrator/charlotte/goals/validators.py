from __future__ import annotations

from typing import Any


def normalize_blockers(blockers: Any) -> list[dict[str, Any]]:
    if not isinstance(blockers, list):
        return []

    normalized: list[dict[str, Any]] = []
    for blocker in blockers:
        if isinstance(blocker, dict):
            normalized.append(blocker)
        elif isinstance(blocker, str):
            normalized.append({"label": blocker, "critical": True})
    return normalized


def has_critical_blocker(blockers: Any) -> bool:
    return any(bool(blocker.get("critical", False)) for blocker in normalize_blockers(blockers))


def blocker_requires_arbitration(blockers: Any) -> bool:
    return any(bool(blocker.get("requires_arbitration", False)) for blocker in normalize_blockers(blockers))


def criteria_ready_for_review(criteria: Any) -> bool:
    if not isinstance(criteria, dict):
        return False
    if criteria.get("ready_for_review") is True:
        return True

    checklist = criteria.get("checklist")
    completed = criteria.get("completed_checklist")
    if isinstance(checklist, list) and checklist:
        if isinstance(completed, list) and set(checklist).issubset(set(completed)):
            return True

        evidence = criteria.get("evidence")
        if isinstance(evidence, dict):
            evidence_completed = evidence.get("checklist_completed")
            if isinstance(evidence_completed, list) and set(checklist).issubset(set(evidence_completed)):
                return True

    if criteria.get("manual_review_required") and criteria.get("completed") is True:
        return True
    return False


def criteria_require_arbitration(criteria: Any) -> bool:
    return isinstance(criteria, dict) and bool(criteria.get("requires_arbitration", False))
