from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class KnowledgeAtomCandidate:
    title: str
    summary: str
    tags: list[str]
    payload: dict[str, Any]


def build_run_candidate(
    *,
    run_id: str,
    run_title: str,
    summary: str,
    context_pack_id: str | None,
    model_call_id: str | None,
) -> KnowledgeAtomCandidate:
    return KnowledgeAtomCandidate(
        title=f"RUN {run_title}",
        summary=summary,
        tags=["phase-01", "bootstrap", "run"],
        payload={
            "run_id": run_id,
            "context_pack_id": context_pack_id,
            "model_call_id": model_call_id,
            "summary": summary,
        },
    )
