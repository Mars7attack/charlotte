from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.persistence.models import Decision, DecisionStatus, SecondBrainNote
from charlotte.second_brain.store import SecondBrainStore


class SecondBrainRetrieval:
    def __init__(self, *, session: Session, store: SecondBrainStore) -> None:
        self.session = session
        self.store = store

    def retrieve(
        self,
        *,
        run_id: str,
        role: str,
        task: str,
        goal_id: str | None,
        source_refs: list[str] | None = None,
        limit: int = 4,
    ) -> dict[str, Any]:
        decisions = self.session.scalars(
            select(Decision)
            .where(Decision.run_id == run_id, Decision.status == DecisionStatus.VALIDATED)
            .order_by(Decision.created_at.desc())
        ).all()
        notes = self.store.search(task, limit=limit, link_depth=1)
        stale_context_warnings = [
            f"Note {note['note_key']} is superseded."
            for note in notes
            if str(note.get("status")) == "superseded"
        ]
        note_rows = self.session.scalars(
            select(SecondBrainNote).where(
                SecondBrainNote.run_id == run_id,
                SecondBrainNote.note_key.in_([str(note["note_key"]) for note in notes]),
            )
        ).all()
        return {
            "runtime_decisions": [
                {"decision_id": decision.id, "title": decision.title, "decision_type": decision.decision_type.value}
                for decision in decisions[:5]
            ],
            "second_brain_notes": notes,
            "second_brain_note_rows": [
                {"note_id": row.id, "note_key": row.note_key, "note_type": row.note_type, "status": row.status}
                for row in note_rows
            ],
            "stale_context_warnings": stale_context_warnings,
            "goal_id": goal_id,
            "role": role,
            "task": task,
            "source_refs": source_refs or [],
        }
