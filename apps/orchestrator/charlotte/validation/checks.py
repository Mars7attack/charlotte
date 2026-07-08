from __future__ import annotations

from typing import Any


TERMINAL_GOAL_STATUSES = {"validated", "rejected", "superseded", "cancelled"}
BLOCKING_GOAL_STATUSES = {"blocked", "needs_input", "needs_review", "needs_arbitration"}
BLOCKING_ARTIFACT_STATUSES = {"blocked", "failed"}
REVIEW_ARTIFACT_STATUSES = {"needs_review", "needs_revision"}


def enum_value(value: Any) -> str:
    return str(getattr(value, "value", value) or "").strip()


def has_meaningful_validation_criteria(criteria: Any) -> bool:
    if not isinstance(criteria, dict):
        return False
    meaningful_keys = [
        key
        for key, value in criteria.items()
        if str(key).strip() and value not in (None, "", [], {}, False)
    ]
    return bool(meaningful_keys)


def critical_blockers(blockers: Any) -> list[dict[str, Any]]:
    if not isinstance(blockers, list):
        return []
    critical: list[dict[str, Any]] = []
    for blocker in blockers:
        if not isinstance(blocker, dict):
            continue
        if bool(blocker.get("critical")):
            critical.append(blocker)
    return critical


def blocker_labels(blockers: Any) -> list[str]:
    if not isinstance(blockers, list):
        return []
    labels: list[str] = []
    for blocker in blockers:
        if isinstance(blocker, dict):
            label = str(blocker.get("label") or blocker.get("reason") or "").strip()
        else:
            label = str(blocker).strip()
        if label:
            labels.append(label)
    return labels


def artifact_gap_labels(readiness_payload: Any, gap_payload: Any, metadata: Any) -> list[str]:
    gaps: list[str] = []
    for payload in (readiness_payload, gap_payload, metadata):
        if not isinstance(payload, dict):
            continue
        for key in ("known_gaps", "readiness_blockers", "warnings"):
            values = payload.get(key)
            if not isinstance(values, list):
                continue
            for value in values:
                label = str(value).strip()
                if label:
                    gaps.append(label)
    return sorted(set(gaps))
