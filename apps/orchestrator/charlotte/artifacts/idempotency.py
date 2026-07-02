from __future__ import annotations

import hashlib
import json
from typing import Any


def stable_hash(payload: Any) -> str:
    serialized = json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def build_source_hash(source_payloads: list[dict[str, Any]]) -> str:
    normalized = [
        {
            "source_type": item.get("source_type"),
            "source_id": item.get("source_id"),
            "content_hash": item.get("content_hash"),
        }
        for item in source_payloads
    ]
    return stable_hash(normalized)


def build_dedupe_key(
    *,
    run_id: str,
    artifact_type: str,
    goal_id: str | None,
    workflow_action_id: str | None,
    contract_version: str,
    source_hash: str,
) -> str:
    return stable_hash(
        {
            "run_id": run_id,
            "artifact_type": artifact_type,
            "goal_id": goal_id,
            "workflow_action_id": workflow_action_id,
            "contract_version": contract_version,
            "source_hash": source_hash,
        }
    )
