from __future__ import annotations

from typing import Any


def build_prototype_report(
    *,
    objective: str,
    hypotheses: list[str],
    files_created: list[str],
    commands: list[dict[str, Any]],
    artifacts: list[dict[str, Any]],
    snapshot: dict[str, Any] | None,
    source_refs: list[dict[str, Any]],
) -> dict[str, Any]:
    tests_passed = all(command.get("exit_code") == 0 for command in commands) if commands else None
    return {
        "objective": objective,
        "hypotheses": hypotheses,
        "files_created_or_modified": files_created,
        "dependencies_installed": [],
        "commands": commands,
        "test_results": {"status": "passed" if tests_passed else "failed" if tests_passed is False else "not_run"},
        "artifacts": artifacts,
        "snapshot": snapshot,
        "limitations": ["LocalSandboxProvider is not strong OS isolation."],
        "risks": [] if tests_passed else ["prototype_checks_failed_or_not_run"],
        "next_recommended_step": "Promote only explicit artifacts after review.",
        "source_refs": source_refs,
    }
