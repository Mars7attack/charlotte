from __future__ import annotations

import hashlib
import shutil
import tarfile
from pathlib import Path

from charlotte.sandbox.providers.base import SandboxSnapshot


def snapshot_workspace(*, session_root: Path, workspace_path: Path) -> SandboxSnapshot:
    snapshots_path = session_root / "snapshots"
    snapshots_path.mkdir(parents=True, exist_ok=True)
    archive_path = snapshots_path / "workspace.tar.gz"
    with tarfile.open(archive_path, "w:gz") as archive:
        archive.add(workspace_path, arcname="workspace", recursive=True, filter=_skip_unsafe_tar_entry)
    return SandboxSnapshot(
        relative_path=str(archive_path.relative_to(session_root)),
        absolute_path=archive_path,
        content_hash=_sha256(archive_path),
        size_bytes=archive_path.stat().st_size,
    )


def copy_workspace_snapshot(*, session_root: Path, workspace_path: Path) -> Path:
    snapshot_path = session_root / "snapshots" / "workspace-copy"
    if snapshot_path.exists():
        shutil.rmtree(snapshot_path)
    shutil.copytree(workspace_path, snapshot_path, symlinks=False)
    return snapshot_path


def _skip_unsafe_tar_entry(info: tarfile.TarInfo) -> tarfile.TarInfo | None:
    if info.issym() or info.islnk():
        return None
    return info


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
