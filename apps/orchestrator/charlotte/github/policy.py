from __future__ import annotations

from charlotte.repo.git import validate_dedicated_branch


PROTECTED_BRANCHES = {"main", "master"}


def validate_github_write(*, branch_name: str, force: bool = False, merge: bool = False, delete: bool = False) -> None:
    if branch_name in PROTECTED_BRANCHES:
        raise RuntimeError("GitHub write refused on protected branch.")
    validate_dedicated_branch(branch_name)
    if force:
        raise RuntimeError("GitHub force push is refused.")
    if merge:
        raise RuntimeError("GitHub merge is refused in Phase 08.")
    if delete:
        raise RuntimeError("GitHub branch deletion is refused in Phase 08.")
