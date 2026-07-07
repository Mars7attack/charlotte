from __future__ import annotations

from pathlib import Path

from charlotte.second_brain.notes import atomic_write_text


def render_moc_markdown(*, title: str, summary: str, note_keys: list[str]) -> str:
    links = [f"- [[{key}]]" for key in note_keys]
    lines = [
        f"# {title}",
        "",
        summary.strip(),
        "",
        "## Linked Notes",
        *(links or ["- none"]),
        "",
    ]
    return "\n".join(lines)


def update_moc(path: Path, *, title: str, summary: str, note_keys: list[str]) -> None:
    atomic_write_text(path, render_moc_markdown(title=title, summary=summary, note_keys=sorted(set(note_keys))))
