from __future__ import annotations

from typing import Any


def bidirectional_link_payload(
    *,
    source_note_key: str,
    target_note_key: str,
    link_type: str = "related_to",
    source_refs: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    payload = {"link_type": link_type, "source_refs": source_refs or []}
    return [
        {"source_note_key": source_note_key, "target_note_key": target_note_key, **payload},
        {"source_note_key": target_note_key, "target_note_key": source_note_key, **payload},
    ]
