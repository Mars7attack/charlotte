from __future__ import annotations

from collections import Counter
from pathlib import Path

from charlotte.second_brain.contracts import ReflectPattern, SecondBrainReflectReport
from charlotte.second_brain.notes import atomic_write_text


def build_reflect_report(
    *,
    notes: list[dict[str, object]],
    links: list[dict[str, object]],
    handoff_paths: list[Path],
) -> dict[str, object]:
    patterns: list[ReflectPattern] = []
    notes_by_type = Counter(str(note.get("note_type") or "unknown") for note in notes)
    for note_type, count in notes_by_type.items():
        if count >= 3:
            patterns.append(
                ReflectPattern(
                    title=f"Repeated {note_type} notes",
                    detail=f"The store contains {count} notes of type {note_type}.",
                    evidence=[str(note.get("note_key")) for note in notes if note.get("note_type") == note_type][:6],
                )
            )

    linked_targets = {str(link.get("target_note_key") or "") for link in links}
    linked_sources = {str(link.get("source_note_key") or "") for link in links}
    orphan_notes = [
        str(note.get("note_key"))
        for note in notes
        if str(note.get("note_type")) not in {"moc", "system", "handoff"}
        and str(note.get("note_key")) not in linked_targets
        and str(note.get("note_key")) not in linked_sources
    ]
    stale_handoffs = [path.name for path in handoff_paths[:-3]] if len(handoff_paths) > 3 else []
    proposed_actions = []
    if orphan_notes:
        proposed_actions.append("Review orphan notes and attach them to a MOC or a bidirectional link.")
    if stale_handoffs:
        proposed_actions.append("Archive or supersede stale handoffs now that newer context exists.")

    return SecondBrainReflectReport(
        notes_count=len(notes),
        links_count=len(links),
        stale_handoffs=stale_handoffs,
        orphan_notes=orphan_notes,
        stale_notes=[],
        patterns=patterns,
        proposed_actions=proposed_actions,
    ).model_dump(mode="json")


def append_reflect_log(path: Path, report: dict[str, object]) -> None:
    previous = path.read_text(encoding="utf-8") if path.exists() else "# Reflect Log\n\n"
    block = [
        "## Reflect",
        "",
        f"- notes_count: {report.get('notes_count', 0)}",
        f"- links_count: {report.get('links_count', 0)}",
        f"- orphan_notes: {len(report.get('orphan_notes', []))}",
        f"- stale_handoffs: {len(report.get('stale_handoffs', []))}",
        "",
    ]
    atomic_write_text(path, previous.rstrip() + "\n\n" + "\n".join(block))
