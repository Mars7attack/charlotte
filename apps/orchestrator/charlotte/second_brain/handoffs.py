from __future__ import annotations

from pathlib import Path

from charlotte.second_brain.idempotency import normalize_title
from charlotte.second_brain.notes import atomic_write_text


def next_handoff_path(root: Path, title: str) -> Path:
    existing = sorted(path for path in root.glob("*.md") if path.name != ".gitkeep")
    sequence = len(existing) + 1
    return root / f"{sequence:03d}-{normalize_title(title)}.md"


def write_handoff(root: Path, title: str, lines: list[str]) -> Path:
    path = next_handoff_path(root, title)
    content = "\n".join(line.rstrip() for line in lines).strip() + "\n"
    atomic_write_text(path, content)
    return path
