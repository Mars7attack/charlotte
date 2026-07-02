from __future__ import annotations

from collections.abc import Mapping

from charlotte.persistence.models import GoalStatus


DEFAULT_ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    GoalStatus.NOT_STARTED.value: {GoalStatus.IN_PROGRESS.value, GoalStatus.CANCELLED.value},
    GoalStatus.IN_PROGRESS.value: {
        GoalStatus.BLOCKED.value,
        GoalStatus.NEEDS_INPUT.value,
        GoalStatus.NEEDS_REVIEW.value,
        GoalStatus.VALIDATED.value,
        GoalStatus.CANCELLED.value,
    },
    GoalStatus.BLOCKED.value: {GoalStatus.IN_PROGRESS.value, GoalStatus.NEEDS_INPUT.value},
    GoalStatus.NEEDS_INPUT.value: {GoalStatus.IN_PROGRESS.value, GoalStatus.CANCELLED.value},
    GoalStatus.NEEDS_REVIEW.value: {
        GoalStatus.VALIDATED.value,
        GoalStatus.REJECTED.value,
        GoalStatus.NEEDS_ARBITRATION.value,
    },
    GoalStatus.NEEDS_ARBITRATION.value: {GoalStatus.IN_PROGRESS.value, GoalStatus.VALIDATED.value},
    GoalStatus.VALIDATED.value: {GoalStatus.SUPERSEDED.value},
}


def allowed_transitions_from_config(config: Mapping[str, object]) -> dict[str, set[str]]:
    raw_transitions = config.get("allowed_transitions", {})
    if not isinstance(raw_transitions, Mapping):
        return DEFAULT_ALLOWED_TRANSITIONS

    transitions: dict[str, set[str]] = {}
    for source, destinations in raw_transitions.items():
        if not isinstance(source, str) or not isinstance(destinations, list):
            continue
        transitions[source] = {value for value in destinations if isinstance(value, str)}
    return transitions or DEFAULT_ALLOWED_TRANSITIONS
