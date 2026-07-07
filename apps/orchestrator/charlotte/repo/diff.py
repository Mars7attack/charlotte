from __future__ import annotations

import subprocess
from pathlib import Path


def inspect_git_status(repo_root: Path) -> dict[str, object]:
    result = _git(repo_root, ["status", "--short"])
    return {
        "status": "completed" if result.returncode == 0 else "failed",
        "stdout_preview": result.stdout[:8_000],
        "stderr_preview": result.stderr[:2_000],
        "files": [line[3:] for line in result.stdout.splitlines() if len(line) > 3],
    }


def inspect_diff(repo_root: Path, *, base_ref: str | None = None, head_ref: str | None = None) -> dict[str, object]:
    args = ["diff", "--stat"]
    if base_ref and head_ref:
        args.append(f"{base_ref}..{head_ref}")
    stat = _git(repo_root, args)
    raw_args = ["diff", "--", "."]
    if base_ref and head_ref:
        raw_args = ["diff", f"{base_ref}..{head_ref}"]
    raw = _git(repo_root, raw_args)
    return {
        "status": "completed" if raw.returncode == 0 else "failed",
        "range": {"base": base_ref, "head": head_ref},
        "stat": stat.stdout[:4_000],
        "diff_preview": raw.stdout[:16_000],
        "stderr_preview": (stat.stderr + raw.stderr)[:2_000],
    }


def _git(repo_root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
