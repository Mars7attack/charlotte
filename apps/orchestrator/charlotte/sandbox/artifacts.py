from __future__ import annotations

import hashlib
import mimetypes
from dataclasses import dataclass
from pathlib import Path

from charlotte.sandbox.providers.base import SandboxArtifactManifestItem


@dataclass(slots=True)
class ArtifactQuota:
    max_files: int = 64
    max_file_bytes: int = 1_000_000
    max_total_bytes: int = 5_000_000
    preview_bytes: int = 4_000


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect_artifact_manifest(
    *,
    artifacts_path: Path,
    quota: ArtifactQuota,
    source_command_id: str | None = None,
) -> list[SandboxArtifactManifestItem]:
    manifest: list[SandboxArtifactManifestItem] = []
    total_size = 0
    if not artifacts_path.exists():
        return manifest

    for path in sorted(artifacts_path.rglob("*")):
        if len(manifest) >= quota.max_files:
            break
        if path.is_symlink() or not path.is_file():
            continue
        relative_path = str(path.relative_to(artifacts_path))
        size_bytes = path.stat().st_size
        if size_bytes > quota.max_file_bytes or total_size + size_bytes > quota.max_total_bytes:
            continue
        total_size += size_bytes
        mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        preview = _preview_text(path, quota.preview_bytes) if mime_type.startswith("text/") else None
        manifest.append(
            SandboxArtifactManifestItem(
                relative_path=relative_path,
                size_bytes=size_bytes,
                content_hash=file_sha256(path),
                mime_type=mime_type,
                source_command_id=source_command_id,
                preview=preview,
            )
        )
    return manifest


def _preview_text(path: Path, limit: int) -> str:
    raw = path.read_bytes()[:limit]
    return raw.decode("utf-8", errors="replace")
