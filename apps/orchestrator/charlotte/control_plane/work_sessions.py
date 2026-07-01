from __future__ import annotations

from typing import Any

from charlotte.persistence.models import Goal, WorkSession, WorkSessionStatus


def build_rollup_report(*, owner: str, goal: Goal, summary: str, blockers: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "owner": owner,
        "goal_id": goal.id,
        "summary": summary,
        "findings": [],
        "blockers": blockers,
        "decisions_proposed": [],
        "recommended_next_action": "review_task" if not blockers else "decision_arbitration",
        "phase_02_placeholder": True,
    }


def summarize_work_session(goal: Goal) -> str:
    return f"Minimal work session opened for goal '{goal.title}' in Phase 02."


def finalize_work_session(work_session: WorkSession, *, summary: str, rollup_report: dict[str, Any]) -> None:
    work_session.summary = summary
    work_session.rollup_report = rollup_report
    work_session.status = WorkSessionStatus.COMPLETED
