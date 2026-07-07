from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from charlotte.artifacts.idempotency import stable_hash
from charlotte.second_brain.boot import build_boot_context
from charlotte.second_brain.contracts import SecondBrainNoteRecord, SecondBrainSearchResult
from charlotte.second_brain.handoffs import write_handoff
from charlotte.second_brain.idempotency import note_key_for_type
from charlotte.second_brain.mocs import update_moc as write_moc_file
from charlotte.second_brain.notes import (
    NOTE_TYPE_DIRECTORIES,
    SYSTEM_NOTE_FILE_NAMES,
    absolute_note_path,
    atomic_write_text,
    parse_note_markdown,
    relative_note_path,
    render_note_markdown,
)
from charlotte.second_brain.reflect import append_reflect_log, build_reflect_report
from charlotte.second_brain.search import build_search_results, filter_entries


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _default_system_content() -> dict[str, str]:
    return {
        "conventions": "# Conventions\n\n- Prisma remains canonical.\n- SQLAlchemy mirrors Prisma.\n- LangGraph remains central.\n",
        "state_of_the_union": (
            "# Charlotte State of the Union\n\n"
            "- Local Second Brain bootstrap for Phase 07.\n"
            "- Store local fichier/index, sans Obsidian, MCP, ni plugin externe.\n"
            "- Les handoffs courts restent sous `handoffs/`.\n"
        ),
        "briefing": "# Briefing\n\n- Prefer bounded context packs.\n- Keep the current run authoritative over long-term memory.\n",
        "invariants": "# Invariants\n\n- Never bypass the Model Router.\n- Never let Second Brain override a validated current-run decision.\n",
    }


def _legacy_summary(raw: str) -> str:
    lines = [line.strip() for line in raw.splitlines() if line.strip() and not line.startswith("#")]
    return " ".join(lines[:4])[:800] if lines else "Legacy note imported during Phase 07."


def _note_type_from_path(root: Path, path: Path) -> str:
    relative = path.relative_to(root)
    if relative.parts[0] == "system":
        return "system"
    if relative.parts[0] == "mocs":
        return "moc"
    if relative.parts[0] == "handoffs":
        return "handoff"
    folder_name = relative.parts[1] if len(relative.parts) > 1 and relative.parts[0] == "notes" else ""
    reverse = {
        "decisions": "decision",
        "invariants": "invariant",
        "brainstorms": "brainstorm",
        "gotchas": "gotcha",
        "patterns": "pattern",
        "runs": "run_summary",
        "agents": "agent_playbook",
    }
    return reverse.get(folder_name, "note")


@dataclass(slots=True)
class SecondBrainWriteResult:
    status: str
    created_notes: list[str]
    updated_notes: list[str]
    warnings: list[str]


class SecondBrainStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.system_path = self.root / "system"
        self.notes_path = self.root / "notes"
        self.mocs_path = self.root / "mocs"
        self.handoffs_path = self.root / "handoffs"
        self.reflect_path = self.root / "reflect"
        self.index_path = self.root / "index"
        self.notes_index_file = self.index_path / "notes.json"
        self.links_index_file = self.index_path / "links.json"
        self.reflect_log_file = self.reflect_path / "reflect-log.md"
        self.legacy_state_of_the_union_file = self.root / "state-of-the-union.md"

    def boot(self) -> dict[str, str]:
        self.system_path.mkdir(parents=True, exist_ok=True)
        self.notes_path.mkdir(parents=True, exist_ok=True)
        self.mocs_path.mkdir(parents=True, exist_ok=True)
        self.handoffs_path.mkdir(parents=True, exist_ok=True)
        self.reflect_path.mkdir(parents=True, exist_ok=True)
        self.index_path.mkdir(parents=True, exist_ok=True)

        for directory in (
            "decisions",
            "invariants",
            "brainstorms",
            "gotchas",
            "patterns",
            "runs",
            "agents",
        ):
            (self.notes_path / directory).mkdir(parents=True, exist_ok=True)

        defaults = _default_system_content()
        for key, file_name in SYSTEM_NOTE_FILE_NAMES.items():
            path = self.system_path / file_name
            if not path.exists():
                content = defaults.get(key, f"# {key.replace('_', ' ').title()}\n")
                if key == "state_of_the_union" and self.legacy_state_of_the_union_file.exists():
                    content = self.legacy_state_of_the_union_file.read_text(encoding="utf-8")
                atomic_write_text(path, content)

        if self.legacy_state_of_the_union_file.exists():
            legacy_content = self.legacy_state_of_the_union_file.read_text(encoding="utf-8")
            canonical_path = self.system_path / SYSTEM_NOTE_FILE_NAMES["state_of_the_union"]
            if canonical_path.read_text(encoding="utf-8") != legacy_content:
                atomic_write_text(canonical_path, legacy_content)

        if not self.notes_index_file.exists():
            atomic_write_text(self.notes_index_file, json.dumps({"notes": []}, ensure_ascii=True, indent=2))
        if not self.links_index_file.exists():
            atomic_write_text(self.links_index_file, json.dumps({"links": []}, ensure_ascii=True, indent=2))
        if not self.reflect_log_file.exists():
            atomic_write_text(self.reflect_log_file, "# Reflect Log\n")

        self.rebuild_index()
        return {
            "root": str(self.root),
            "notes_index": str(self.notes_index_file),
            "links_index": str(self.links_index_file),
            "state_of_the_union": str(self.system_path / SYSTEM_NOTE_FILE_NAMES["state_of_the_union"]),
        }

    def _read_notes_index(self) -> list[dict[str, Any]]:
        if not self.notes_index_file.exists():
            return []
        payload = json.loads(self.notes_index_file.read_text(encoding="utf-8"))
        return list(payload.get("notes", []))

    def _read_links_index(self) -> list[dict[str, Any]]:
        if not self.links_index_file.exists():
            return []
        payload = json.loads(self.links_index_file.read_text(encoding="utf-8"))
        return list(payload.get("links", []))

    def _write_notes_index(self, notes: list[dict[str, Any]]) -> None:
        atomic_write_text(self.notes_index_file, json.dumps({"notes": notes}, ensure_ascii=True, indent=2))

    def _write_links_index(self, links: list[dict[str, Any]]) -> None:
        atomic_write_text(self.links_index_file, json.dumps({"links": links}, ensure_ascii=True, indent=2))

    def search(
        self,
        query: str,
        limit: int = 3,
        *,
        allowed_note_keys: set[str] | None = None,
        note_types: set[str] | None = None,
        statuses: set[str] | None = None,
        tags: set[str] | None = None,
        link_depth: int = 1,
        max_reads: int = 6,
    ) -> list[dict[str, Any]]:
        notes = filter_entries(self._read_notes_index(), note_types=note_types, statuses=statuses, tags=tags)
        if allowed_note_keys is not None:
            notes = [entry for entry in notes if str(entry.get("note_key") or "") in allowed_note_keys]
        links = self._read_links_index()
        results = build_search_results(notes, query=query, limit=min(limit, max_reads), link_depth=link_depth, links=links)
        if results:
            return results

        for entry in notes:
            if entry.get("note_key") == "briefing":
                fallback = SecondBrainSearchResult(
                    note_key="briefing",
                    note_type="system",
                    title=str(entry.get("title") or "Briefing"),
                    summary=str(entry.get("summary") or ""),
                    status=str(entry.get("status") or "active"),
                    file_path=str(entry.get("path") or entry.get("file_path") or ""),
                    tags=[str(tag) for tag in entry.get("tags", [])],
                    score=1.0,
                    content_hash=str(entry.get("content_hash") or ""),
                    source_refs=entry.get("source_refs") or [],
                    linked_note_keys=[],
                )
                return [fallback.model_dump(mode="json")]
        return []

    def get_note(self, note_key: str) -> dict[str, Any] | None:
        for entry in self._read_notes_index():
            if entry.get("note_key") != note_key:
                continue
            path = self.root / str(entry.get("path") or entry.get("file_path"))
            if not path.exists():
                return None
            return {
                **entry,
                "content_markdown": path.read_text(encoding="utf-8"),
            }
        return None

    def write_note(self, note: SecondBrainNoteRecord | dict[str, Any]) -> dict[str, Any]:
        self.boot()
        if isinstance(note, SecondBrainNoteRecord):
            record = note
        else:
            note_payload = dict(note)
            if not str(note_payload.get("file_path") or "").strip():
                note_payload["file_path"] = relative_note_path(
                    root=self.root,
                    note_key=str(note_payload.get("note_key") or ""),
                    note_type=str(note_payload.get("note_type") or "note"),
                )
            record = SecondBrainNoteRecord.model_validate(note_payload)
        relative_path = relative_note_path(root=self.root, note_key=record.note_key, note_type=record.note_type)
        absolute_path = self.root / relative_path
        record = record.model_copy(
            update={
                "file_path": relative_path,
                "frontmatter": {
                    **record.frontmatter,
                    "note_key": record.note_key,
                    "note_type": record.note_type,
                    "status": record.status,
                    "tags": record.tags,
                    "linked_moc_keys": record.linked_moc_keys,
                    "source_atom_ids": record.source_atom_ids,
                    "source_refs": [item.model_dump(mode="json") for item in record.source_refs],
                    "content_hash": record.content_hash,
                },
            }
        )
        atomic_write_text(absolute_path, render_note_markdown(record))
        notes = self._read_notes_index()
        entry = {
            "note_key": record.note_key,
            "note_type": record.note_type,
            "title": record.title,
            "summary": record.summary,
            "status": record.status,
            "tags": record.tags,
            "path": record.file_path,
            "content_hash": record.content_hash,
            "linked_note_keys": record.linked_moc_keys,
            "source_refs": [item.model_dump(mode="json") for item in record.source_refs],
            "content_markdown": record.content_markdown,
            "updated_at": _now_iso(),
        }
        existing_index = next((index for index, item in enumerate(notes) if item.get("note_key") == record.note_key), None)
        if existing_index is None:
            notes.append(entry)
        else:
            notes[existing_index] = {**notes[existing_index], **entry}
        self._write_notes_index(notes)
        return entry

    def update_note(self, note: SecondBrainNoteRecord | dict[str, Any]) -> dict[str, Any]:
        return self.write_note(note)

    def write_links(self, source_note_key: str, links: list[dict[str, Any]]) -> list[dict[str, Any]]:
        current = self._read_links_index()
        created: list[dict[str, Any]] = []
        logical_keys = {
            (str(item.get("source_note_key")), str(item.get("target_note_key")), str(item.get("link_type"))): item
            for item in current
        }
        for link in links:
            payload = {
                "source_note_key": source_note_key,
                "target_note_key": str(link.get("target_note_key") or ""),
                "link_type": str(link.get("link_type") or "related_to"),
                "source_refs": link.get("source_refs") or [],
                "created_at": _now_iso(),
            }
            key = (payload["source_note_key"], payload["target_note_key"], payload["link_type"])
            if not payload["target_note_key"] or key in logical_keys:
                continue
            logical_keys[key] = payload
            created.append(payload)
        if created:
            self._write_links_index(list(logical_keys.values()))
        return created

    def update_moc(self, *, moc_key: str, title: str, summary: str, note_keys: list[str]) -> str:
        self.boot()
        path = absolute_note_path(root=self.root, note_key=moc_key, note_type="moc")
        write_moc_file(path, title=title, summary=summary, note_keys=note_keys)
        self.write_note(
            {
                "note_key": moc_key,
                "note_type": "moc",
                "title": title,
                "status": "active",
                "file_path": str(path.relative_to(self.root)),
                "frontmatter": {"status": "active", "linked_notes": note_keys},
                "content_markdown": summary,
                "summary": summary,
                "tags": ["moc"],
                "source_atom_ids": [],
                "source_refs": [],
                "content_hash": stable_hash({"title": title, "summary": summary, "note_keys": sorted(note_keys)}),
                "linked_moc_keys": [],
            }
        )
        return str(path.relative_to(self.root))

    def write_handoff(self, *, title: str, handoff_lines: list[str]) -> str:
        self.boot()
        path = write_handoff(self.handoffs_path, title, handoff_lines)
        return str(path.relative_to(self.root))

    def build_boot_context(self, *, max_handoffs: int = 3) -> dict[str, object]:
        self.boot()
        handoff_paths = sorted(self.handoffs_path.glob("*.md"))
        note_refs = [entry["note_key"] for entry in self._read_notes_index()[:8] if entry.get("note_type") != "handoff"]
        return build_boot_context(
            conventions_path=self.system_path / SYSTEM_NOTE_FILE_NAMES["conventions"],
            state_of_the_union_path=self.system_path / SYSTEM_NOTE_FILE_NAMES["state_of_the_union"],
            briefing_path=self.system_path / SYSTEM_NOTE_FILE_NAMES["briefing"],
            invariants_path=self.system_path / SYSTEM_NOTE_FILE_NAMES["invariants"],
            handoff_paths=handoff_paths[-max_handoffs:],
            note_refs=note_refs,
        )

    def reflect(self) -> dict[str, object]:
        self.boot()
        notes = self._read_notes_index()
        links = self._read_links_index()
        handoff_paths = sorted(self.handoffs_path.glob("*.md"))
        report = build_reflect_report(notes=notes, links=links, handoff_paths=handoff_paths)
        append_reflect_log(self.reflect_log_file, report)
        return report

    def rebuild_index(self) -> dict[str, int]:
        notes: list[dict[str, Any]] = []
        file_paths = sorted(
            path
            for path in self.root.rglob("*.md")
            if ".gitkeep" not in path.name and "reflect-log.md" not in path.name
        )
        previous = {str(item.get("path")): item for item in self._read_notes_index()} if self.notes_index_file.exists() else {}
        for path in file_paths:
            note_type = _note_type_from_path(self.root, path)
            note_key = "state_of_the_union" if path.name == "state-of-the-union.md" else path.stem
            raw = path.read_text(encoding="utf-8")
            content_hash = stable_hash({"path": str(path.relative_to(self.root)), "content": raw})
            source_refs = previous.get(str(path.relative_to(self.root)), {}).get("source_refs", [])
            tags = previous.get(str(path.relative_to(self.root)), {}).get("tags", [])
            source_atom_ids = previous.get(str(path.relative_to(self.root)), {}).get("source_atom_ids", [])
            linked_moc_keys = previous.get(str(path.relative_to(self.root)), {}).get("linked_note_keys", [])
            summary = previous.get(str(path.relative_to(self.root)), {}).get("summary", _legacy_summary(raw))
            record = parse_note_markdown(
                file_path=path,
                note_key=note_key,
                note_type=note_type,
                summary=summary,
                tags=tags,
                source_atom_ids=source_atom_ids,
                source_refs=source_refs,
                linked_moc_keys=linked_moc_keys,
                content_hash=content_hash,
            )
            notes.append(
                {
                    "note_key": record.note_key,
                    "note_type": record.note_type,
                    "title": record.title,
                    "summary": record.summary,
                    "status": record.status,
                    "tags": record.tags,
                    "path": str(path.relative_to(self.root)),
                    "content_hash": record.content_hash,
                    "linked_note_keys": record.linked_moc_keys,
                    "source_refs": source_refs,
                    "content_markdown": record.content_markdown,
                    "updated_at": _now_iso(),
                }
            )
        self._write_notes_index(notes)
        if not self.links_index_file.exists():
            self._write_links_index([])
        return {"notes": len(notes), "links": len(self._read_links_index())}

    def verify_store(self) -> dict[str, Any]:
        self.boot()
        notes = self._read_notes_index()
        links = self._read_links_index()
        broken_paths = [item["path"] for item in notes if not (self.root / str(item.get("path"))).exists()]
        note_keys = {str(item.get("note_key")) for item in notes}
        broken_links = [
            f"{item.get('source_note_key')}->{item.get('target_note_key')}"
            for item in links
            if str(item.get("source_note_key")) not in note_keys or str(item.get("target_note_key")) not in note_keys
        ]
        return {
            "ok": not broken_paths and not broken_links,
            "notes_count": len(notes),
            "links_count": len(links),
            "broken_paths": broken_paths,
            "broken_links": broken_links,
        }

    def update(
        self,
        *,
        title: str,
        summary: str,
        tags: list[str],
        handoff_lines: list[str],
    ) -> SecondBrainWriteResult:
        self.boot()
        if not summary.strip():
            return SecondBrainWriteResult(status="skipped", created_notes=[], updated_notes=[], warnings=["empty_summary"])

        relative_handoff_path = self.write_handoff(title=title, handoff_lines=handoff_lines)
        note_key = note_key_for_type("handoff", title)
        notes = self._read_notes_index()
        notes.append(
            {
                "note_key": note_key,
                "note_type": "handoff",
                "title": title,
                "summary": summary,
                "status": "active",
                "tags": tags,
                "path": relative_handoff_path,
                "content_hash": stable_hash({"title": title, "summary": summary, "handoff": handoff_lines}),
                "linked_note_keys": [],
                "source_refs": [],
                "content_markdown": summary,
                "updated_at": _now_iso(),
            }
        )
        deduped = {str(item["path"]): item for item in notes}
        self._write_notes_index(list(deduped.values()))
        return SecondBrainWriteResult(
            status="created",
            created_notes=[relative_handoff_path],
            updated_notes=[],
            warnings=[],
        )
