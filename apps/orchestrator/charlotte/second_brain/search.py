from __future__ import annotations

from collections import defaultdict
from typing import Any

from charlotte.second_brain.contracts import SecondBrainSearchResult


def score_note(entry: dict[str, Any], query: str) -> float:
    title = str(entry.get("title") or "").lower()
    summary = str(entry.get("summary") or "").lower()
    tags = [str(tag).lower() for tag in entry.get("tags", [])]
    content = str(entry.get("content_markdown") or "").lower()
    query_lower = query.strip().lower()
    score = 0.0
    if not query_lower:
        return score
    if query_lower in title:
        score += 8.0
    if query_lower in summary:
        score += 5.0
    if any(query_lower in tag for tag in tags):
        score += 3.0
    if query_lower in content:
        score += 2.0
    return score


def filter_entries(
    entries: list[dict[str, Any]],
    *,
    note_types: set[str] | None,
    statuses: set[str] | None,
    tags: set[str] | None,
) -> list[dict[str, Any]]:
    filtered: list[dict[str, Any]] = []
    for entry in entries:
        if note_types and str(entry.get("note_type")) not in note_types:
            continue
        if statuses and str(entry.get("status")) not in statuses:
            continue
        entry_tags = {str(tag) for tag in entry.get("tags", [])}
        if tags and not entry_tags.intersection(tags):
            continue
        filtered.append(entry)
    return filtered


def build_search_results(
    entries: list[dict[str, Any]],
    *,
    query: str,
    limit: int,
    link_depth: int,
    links: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    links_by_source: dict[str, list[str]] = defaultdict(list)
    for link in links:
        source = str(link.get("source_note_key") or "")
        target = str(link.get("target_note_key") or "")
        if source and target:
            links_by_source[source].append(target)

    ranked = sorted(
        (
            (
                score_note(entry, query),
                entry,
            )
            for entry in entries
        ),
        key=lambda item: (item[0], item[1].get("updated_at") or item[1].get("created_at") or ""),
        reverse=True,
    )
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for score, entry in ranked:
        if score <= 0:
            continue
        note_key = str(entry.get("note_key") or "")
        if note_key in seen:
            continue
        seen.add(note_key)
        linked_note_keys = links_by_source.get(note_key, []) if link_depth > 0 else []
        payload = SecondBrainSearchResult(
            note_key=note_key,
            note_type=str(entry.get("note_type") or "note"),
            title=str(entry.get("title") or note_key),
            summary=str(entry.get("summary") or ""),
            status=str(entry.get("status") or "active"),
            file_path=str(entry.get("path") or entry.get("file_path") or ""),
            tags=[str(tag) for tag in entry.get("tags", [])],
            score=score,
            content_hash=str(entry.get("content_hash") or ""),
            source_refs=entry.get("source_refs") or [],
            linked_note_keys=linked_note_keys,
        )
        selected.append(payload.model_dump(mode="json"))
        if len(selected) >= limit:
            break
    return selected
