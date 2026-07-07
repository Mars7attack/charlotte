from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class SandboxSessionRequest:
    session_id: str
    run_id: str | None = None
    workflow_action_id: str | None = None
    agent_session_id: str | None = None
    goal_id: str | None = None
    capabilities: list[str] = field(default_factory=list)
    workspace_mode: str = "empty"
    source_repo_path: Path | None = None
    copy_repo: bool = False
    config: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class SandboxSessionHandle:
    session_id: str
    root_path: Path
    workspace_path: Path
    artifacts_path: Path
    home_path: Path
    capabilities: list[str] = field(default_factory=list)
    config: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class SandboxCommandRequest:
    command: list[str]
    cwd: str = "."
    timeout_ms: int = 30_000
    env: dict[str, str] = field(default_factory=dict)
    allow_shell: bool = False
    reason: str = ""
    network_scope: str = "none"
    source_command_id: str | None = None


@dataclass(slots=True)
class SandboxCommandResult:
    command: list[str]
    exit_code: int
    stdout_preview: str
    stderr_preview: str
    duration_ms: int
    files_changed: list[str]
    artifacts_created: list[str]
    timed_out: bool = False
    denied_reason: str | None = None
    cwd: str | None = None
    env_summary: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class SandboxFileRead:
    relative_path: str
    content_preview: str
    size_bytes: int
    truncated: bool
    binary: bool


@dataclass(slots=True)
class SandboxFileWrite:
    relative_path: str
    size_bytes: int
    content_hash: str


@dataclass(slots=True)
class SandboxFileEntry:
    relative_path: str
    size_bytes: int
    is_dir: bool
    binary: bool = False


@dataclass(slots=True)
class SandboxArtifactManifestItem:
    relative_path: str
    size_bytes: int
    content_hash: str
    mime_type: str
    source_command_id: str | None
    preview: str | None


@dataclass(slots=True)
class SandboxSnapshot:
    relative_path: str
    absolute_path: Path
    content_hash: str
    size_bytes: int


class SandboxProvider(ABC):
    provider_name = "base"

    @abstractmethod
    def create_session(self, request: SandboxSessionRequest | str) -> SandboxSessionHandle:
        raise NotImplementedError

    @abstractmethod
    def run_command(
        self,
        handle: SandboxSessionHandle,
        command: SandboxCommandRequest | list[str],
    ) -> SandboxCommandResult:
        raise NotImplementedError

    @abstractmethod
    def read_file(self, handle: SandboxSessionHandle, relative_path: str) -> SandboxFileRead:
        raise NotImplementedError

    @abstractmethod
    def write_file(self, handle: SandboxSessionHandle, relative_path: str, content: str) -> SandboxFileWrite:
        raise NotImplementedError

    @abstractmethod
    def list_files(self, handle: SandboxSessionHandle, relative_path: str = ".") -> list[SandboxFileEntry]:
        raise NotImplementedError

    @abstractmethod
    def get_artifacts(self, handle: SandboxSessionHandle) -> list[SandboxArtifactManifestItem]:
        raise NotImplementedError

    @abstractmethod
    def snapshot(self, handle: SandboxSessionHandle) -> SandboxSnapshot:
        raise NotImplementedError

    @abstractmethod
    def destroy(self, handle: SandboxSessionHandle) -> None:
        raise NotImplementedError
