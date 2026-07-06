from __future__ import annotations

from typing import Iterable

from charlotte.artifacts.v1_contracts import ArtifactReadiness


def normalize_source_coverage(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        text = str(value).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        ordered.append(text)
    return ordered


def derive_readiness_status(
    *,
    blockers: list[str],
    known_gaps: list[str],
    has_minimum_content: bool,
) -> str:
    if blockers:
        return "blocked"
    if known_gaps:
        return "draft"
    if has_minimum_content:
        return "ready_for_finalization"
    return "needs_review"


def build_artifact_readiness(
    *,
    artifact_key: str,
    canonical_key: str,
    artifact_family: str,
    readiness_status: str,
    readiness_blockers: list[str],
    known_gaps: list[str],
    source_coverage: list[str],
    current_version_id: str | None = None,
) -> ArtifactReadiness:
    return ArtifactReadiness(
        artifact_key=artifact_key,
        canonical_key=canonical_key,
        artifact_family=artifact_family,
        readiness_status=readiness_status,
        readiness_blockers=readiness_blockers,
        known_gaps=known_gaps,
        source_coverage=normalize_source_coverage(source_coverage),
        current_version_id=current_version_id,
    )
