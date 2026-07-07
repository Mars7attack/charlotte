from __future__ import annotations

from typing import Any


def build_source_aware_ref(
    *,
    source_type: str,
    source_id: str,
    version: str | None = None,
    hash_value: str | None = None,
    status: str | None = None,
    priority: int | None = None,
) -> dict[str, Any]:
    return {
        "source_type": source_type,
        "source_id": source_id,
        "version": version,
        "hash": hash_value,
        "status": status,
        "priority": priority,
    }


def with_source_awareness(
    payload: dict[str, Any],
    *,
    second_brain_refs: list[dict[str, Any]],
    compression_refs: list[dict[str, Any]],
    excluded_sources: list[dict[str, Any]] | None = None,
    stale_context_warnings: list[str] | None = None,
) -> dict[str, Any]:
    return {
        **payload,
        "second_brain_refs": second_brain_refs,
        "compression_refs": compression_refs,
        "excluded_sources": excluded_sources or [],
        "stale_context_warnings": stale_context_warnings or [],
    }
