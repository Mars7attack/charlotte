from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class SecondBrainWriteResult:
    status: str
    created_notes: list[str]
    updated_notes: list[str]
    warnings: list[str]


class SecondBrainStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.notes_path = self.root / "notes"
        self.index_path = self.root / "index"
        self.handoffs_path = self.root / "handoffs"
        self.notes_index_file = self.index_path / "notes.json"
        self.state_of_the_union_file = self.root / "state-of-the-union.md"

    def boot(self) -> dict[str, str]:
        self.notes_path.mkdir(parents=True, exist_ok=True)
        self.index_path.mkdir(parents=True, exist_ok=True)
        self.handoffs_path.mkdir(parents=True, exist_ok=True)

        if not self.state_of_the_union_file.exists():
            self.state_of_the_union_file.write_text(
                "# Charlotte State of the Union\n\n"
                "- Local Second Brain bootstrap for Phase 01.\n"
                "- No Obsidian, MCP, or external vault dependency.\n",
                encoding="utf-8",
            )

        if not self.notes_index_file.exists():
            self.notes_index_file.write_text(json.dumps({"notes": []}, indent=2), encoding="utf-8")

        return {
            "root": str(self.root),
            "notes_index": str(self.notes_index_file),
            "state_of_the_union": str(self.state_of_the_union_file),
        }

    def search(self, query: str, limit: int = 3) -> list[dict[str, str]]:
        self.boot()
        query_lower = query.lower()
        index = json.loads(self.notes_index_file.read_text(encoding="utf-8"))
        notes = index.get("notes", [])
        results: list[dict[str, str]] = []
        for note in notes:
            haystack = " ".join(
                [
                    note.get("title", ""),
                    note.get("summary", ""),
                    " ".join(note.get("tags", [])),
                ]
            ).lower()
            if query_lower in haystack:
                results.append(note)
            if len(results) >= limit:
                break
        return results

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

        handoff_name = f"{title.lower().replace(' ', '-')}.md"
        handoff_path = self.handoffs_path / handoff_name
        handoff_content = "\n".join(handoff_lines).strip() + "\n"
        handoff_path.write_text(handoff_content, encoding="utf-8")

        index = json.loads(self.notes_index_file.read_text(encoding="utf-8"))
        index.setdefault("notes", []).append(
            {
                "title": title,
                "summary": summary,
                "tags": tags,
                "path": str(handoff_path.relative_to(self.root)),
            }
        )
        self.notes_index_file.write_text(json.dumps(index, indent=2), encoding="utf-8")

        return SecondBrainWriteResult(
            status="created",
            created_notes=[str(handoff_path.relative_to(self.root))],
            updated_notes=[],
            warnings=[],
        )

    def reflect(self) -> dict[str, int]:
        self.boot()
        index = json.loads(self.notes_index_file.read_text(encoding="utf-8"))
        return {"notes_count": len(index.get("notes", []))}
