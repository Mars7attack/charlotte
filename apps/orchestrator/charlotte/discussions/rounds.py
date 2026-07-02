from __future__ import annotations

DISCUSSION_ROUND_SEQUENCE: tuple[str, ...] = ("position", "objection", "response")
DISCUSSION_SUMMARY_ROUND = "summary"
MAX_DISCUSSION_ROUNDS = 4


def bounded_round_sequence(max_rounds: int) -> tuple[str, ...]:
    rounds = [*DISCUSSION_ROUND_SEQUENCE[: max(0, min(len(DISCUSSION_ROUND_SEQUENCE), max_rounds - 1))]]
    if max_rounds > 0:
        rounds.append(DISCUSSION_SUMMARY_ROUND)
    return tuple(rounds[:max_rounds])
