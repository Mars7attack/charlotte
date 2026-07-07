from __future__ import annotations

import re
from typing import Any

from charlotte.artifacts.idempotency import stable_hash


_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def normalize_title(value: str) -> str:
    normalized = _NON_ALNUM.sub("-", value.strip().lower()).strip("-")
    return normalized or "untitled"


def note_key_for_type(note_type: str, title: str, *, run_id: str | None = None) -> str:
    normalized = normalize_title(title)
    if note_type in {"run_summary", "handoff"} and run_id:
        return f"{note_type}-{normalize_title(run_id)}-{normalized}"
    return f"{note_type}-{normalized}"


def moc_key_for_name(name: str) -> str:
    return f"moc-{normalize_title(name)}"


def build_second_brain_source_hash(source_refs: list[dict[str, Any]]) -> str:
    return stable_hash(
        [
            {
                "source_type": item.get("source_type"),
                "source_id": item.get("source_id"),
                "status": item.get("status"),
                "content_hash": item.get("content_hash"),
            }
            for item in source_refs
        ]
    )


def build_second_brain_dedupe_key(
    *,
    run_id: str,
    update_kind: str,
    atom_type: str,
    contract_version: str,
    source_hash: str,
) -> str:
    return stable_hash(
        {
            "run_id": run_id,
            "update_kind": update_kind,
            "atom_type": atom_type,
            "contract_version": contract_version,
            "source_hash": source_hash,
        }
    )
