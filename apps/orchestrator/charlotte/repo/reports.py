from __future__ import annotations

from typing import Any

from charlotte.repo.diff import inspect_diff, inspect_git_status
from charlotte.repo.explorer import RepoExplorer


def build_repo_exploration_report(
    *,
    explorer: RepoExplorer,
    target: str,
    source_refs: list[dict[str, Any]],
    query: str | None = None,
    include_diff: bool = True,
) -> dict[str, Any]:
    file_paths = explorer.list_files(target, limit=40)
    inspected = []
    for path in file_paths[:12]:
        try:
            inspected.append(explorer.read_file(path))
        except RuntimeError:
            continue
    search_results = explorer.search_text(query, target, limit=20) if query else []
    diff_summary = inspect_diff(explorer.repo_root) if include_diff else None
    git_status = inspect_git_status(explorer.repo_root)
    conventions = explorer.summarize_conventions(inspected)
    return {
        "target": target,
        "source_refs": source_refs,
        "files_inspected": [
            {"path": item.path, "size_bytes": item.size_bytes, "binary": item.binary, "preview": item.preview[:1000]}
            for item in inspected
        ],
        "conventions": conventions,
        "invariants_candidates": _candidate_invariants(conventions),
        "risks": _risks_from_status(git_status),
        "diff_summary": diff_summary,
        "git_status": git_status,
        "search_results": search_results,
        "gaps": [] if inspected else ["no_files_inspected"],
        "recommendations": ["Keep repo exploration read-only unless a sandbox workspace has write grants."],
    }


def _candidate_invariants(conventions: dict[str, object]) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    if conventions.get("has_prisma"):
        candidates.append({"type": "schema", "summary": "Prisma remains the canonical schema surface."})
    if conventions.get("has_pyproject"):
        candidates.append({"type": "python", "summary": "Python runtime should be validated through orchestrator tests."})
    if conventions.get("has_package_json"):
        candidates.append({"type": "node", "summary": "Dashboard checks should run through workspace npm scripts."})
    return candidates


def _risks_from_status(git_status: dict[str, object]) -> list[str]:
    files = git_status.get("files")
    if isinstance(files, list) and files:
        return ["working_tree_has_existing_changes"]
    return []
