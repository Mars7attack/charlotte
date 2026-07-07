from __future__ import annotations

import re
import subprocess
from pathlib import Path


DEDICATED_BRANCH_RE = re.compile(r"^charlotte/run-[A-Za-z0-9_-]+/[A-Za-z0-9._-]+$")


def validate_dedicated_branch(branch_name: str) -> None:
    if branch_name in {"main", "master"}:
        raise RuntimeError("Direct writes to main/master are refused.")
    if not DEDICATED_BRANCH_RE.match(branch_name):
        raise RuntimeError("Git writes require a dedicated charlotte/run-{run_id}/{slug} branch.")


def git_command(repo_root: Path, args: list[str]) -> dict[str, object]:
    if args[:1] == ["push"] and any(item in {"--force", "-f"} for item in args):
        raise RuntimeError("Force push is refused.")
    if args[:1] == ["checkout"] and any(item in {"main", "master"} for item in args[1:]):
        raise RuntimeError("Checkout to protected branch is refused for write operations.")
    result = subprocess.run(["git", *args], cwd=repo_root, capture_output=True, text=True, check=False)
    return {
        "status": "completed" if result.returncode == 0 else "failed",
        "exit_code": result.returncode,
        "stdout_preview": result.stdout[:8_000],
        "stderr_preview": result.stderr[:4_000],
    }
