from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from charlotte.second_brain.contracts import SecondBrainNoteRecord


NOTE_TYPE_DIRECTORIES: dict[str, str] = {
    "decision": "notes/decisions",
    "invariant": "notes/invariants",
    "brainstorm": "notes/brainstorms",
    "gotcha": "notes/gotchas",
    "pattern": "notes/patterns",
    "run_summary": "notes/runs",
    "agent_playbook": "notes/agents",
    "handoff": "handoffs",
    "moc": "mocs",
    "system": "system",
}

SYSTEM_NOTE_FILE_NAMES: dict[str, str] = {
    "conventions": "conventions.md",
    "state_of_the_union": "state-of-the-union.md",
    "briefing": "briefing.md",
    "invariants": "invariants.md",
}


def relative_note_path(*, root: Path, note_key: str, note_type: str) -> str:
    directory = NOTE_TYPE_DIRECTORIES.get(note_type, "notes")
    if note_type == "system":
        file_name = SYSTEM_NOTE_FILE_NAMES.get(note_key, f"{note_key}.md")
    else:
        file_name = f"{note_key}.md"
    return str((Path(directory) / file_name).as_posix())


def absolute_note_path(*, root: Path, note_key: str, note_type: str) -> Path:
    return root / relative_note_path(root=root, note_key=note_key, note_type=note_type)


def render_note_markdown(note: SecondBrainNoteRecord) -> str:
    frontmatter = yaml.safe_dump(note.frontmatter, sort_keys=True, allow_unicode=False).strip()
    linked_keys = note.linked_moc_keys
    source_lines = [
        f"- `{source.source_type}` `{source.source_id}`"
        + (f" ({source.title})" if source.title else "")
        for source in note.source_refs
    ]
    link_lines = [f"- [[{key}]]" for key in linked_keys]
    sections = [
        "---",
        frontmatter if frontmatter else "{}",
        "---",
        f"# {note.title}",
        "",
        note.content_markdown.strip(),
        "",
        "## Sources",
        *(source_lines or ["- none"]),
        "",
        "## Links",
        *(link_lines or ["- none"]),
        "",
    ]
    return "\n".join(sections)


def parse_note_markdown(
    *,
    file_path: Path,
    note_key: str,
    note_type: str,
    summary: str,
    tags: list[str],
    source_atom_ids: list[str],
    source_refs: list[dict[str, Any]],
    linked_moc_keys: list[str],
    content_hash: str,
) -> SecondBrainNoteRecord:
    raw = file_path.read_text(encoding="utf-8")
    frontmatter: dict[str, Any] = {}
    content = raw
    if raw.startswith("---\n"):
        _, _, remainder = raw.partition("---\n")
        frontmatter_block, _, body = remainder.partition("\n---\n")
        try:
            parsed = yaml.safe_load(frontmatter_block)
            if isinstance(parsed, dict):
                frontmatter = parsed
        except yaml.YAMLError:
            frontmatter = {}
        content = body
    title = file_path.stem.replace("-", " ").title()
    for line in content.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            break
    body_lines = []
    skip_headers = {"## Sources", "## Links"}
    for line in content.splitlines():
        if line.strip() in skip_headers:
            break
        if line.startswith("# "):
            continue
        body_lines.append(line)
    body = "\n".join(body_lines).strip()
    return SecondBrainNoteRecord(
        note_key=note_key,
        note_type=note_type,
        title=title,
        status=str(frontmatter.get("status") or "active"),
        file_path=str(file_path),
        frontmatter=frontmatter,
        content_markdown=body or summary,
        summary=summary,
        tags=tags,
        source_atom_ids=source_atom_ids,
        source_refs=source_refs,
        content_hash=content_hash,
        linked_moc_keys=linked_moc_keys,
    )


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(f"{path.suffix}.tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)
