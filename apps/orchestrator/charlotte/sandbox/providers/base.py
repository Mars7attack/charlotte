from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class SandboxSessionHandle:
    session_id: str
    root_path: Path


@dataclass(slots=True)
class SandboxCommandResult:
    command: list[str]
    exit_code: int
    stdout_preview: str
    stderr_preview: str
    duration_ms: int
    files_changed: list[str]
    artifacts_created: list[str]


class SandboxProvider(ABC):
    @abstractmethod
    def create_session(self, session_id: str) -> SandboxSessionHandle:
        raise NotImplementedError

    @abstractmethod
    def run_command(self, handle: SandboxSessionHandle, command: list[str]) -> SandboxCommandResult:
        raise NotImplementedError

    @abstractmethod
    def read_file(self, handle: SandboxSessionHandle, relative_path: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def write_file(self, handle: SandboxSessionHandle, relative_path: str, content: str) -> Path:
        raise NotImplementedError

    @abstractmethod
    def list_files(self, handle: SandboxSessionHandle) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def destroy(self, handle: SandboxSessionHandle) -> None:
        raise NotImplementedError
