from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from time import perf_counter

from charlotte.sandbox.providers.base import SandboxCommandResult, SandboxProvider, SandboxSessionHandle


class LocalSandboxProvider(SandboxProvider):
    def __init__(self, *, root: Path, allowed_commands: list[list[str]]) -> None:
        self.root = root
        self.allowed_commands = allowed_commands
        self.root.mkdir(parents=True, exist_ok=True)

    def create_session(self, session_id: str) -> SandboxSessionHandle:
        session_root = self.root / session_id
        session_root.mkdir(parents=True, exist_ok=True)
        return SandboxSessionHandle(session_id=session_id, root_path=session_root)

    def run_command(self, handle: SandboxSessionHandle, command: list[str]) -> SandboxCommandResult:
        if command not in self.allowed_commands:
            raise RuntimeError(f"Command not allowed in Phase 01 local sandbox: {command!r}")

        started = perf_counter()
        result = subprocess.run(
            command,
            cwd=handle.root_path,
            check=False,
            capture_output=True,
            text=True,
        )
        duration_ms = int((perf_counter() - started) * 1000)
        return SandboxCommandResult(
            command=command,
            exit_code=result.returncode,
            stdout_preview=result.stdout[:4000],
            stderr_preview=result.stderr[:4000],
            duration_ms=duration_ms,
            files_changed=[],
            artifacts_created=[],
        )

    def read_file(self, handle: SandboxSessionHandle, relative_path: str) -> str:
        return self._safe_path(handle, relative_path).read_text(encoding="utf-8")

    def write_file(self, handle: SandboxSessionHandle, relative_path: str, content: str) -> Path:
        target = self._safe_path(handle, relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def list_files(self, handle: SandboxSessionHandle) -> list[str]:
        return [str(path.relative_to(handle.root_path)) for path in handle.root_path.rglob("*") if path.is_file()]

    def destroy(self, handle: SandboxSessionHandle) -> None:
        shutil.rmtree(handle.root_path, ignore_errors=True)

    def _safe_path(self, handle: SandboxSessionHandle, relative_path: str) -> Path:
        candidate = (handle.root_path / relative_path).resolve()
        if handle.root_path.resolve() not in candidate.parents and candidate != handle.root_path.resolve():
            raise RuntimeError("Sandbox path escape detected.")
        return candidate
