from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
from pathlib import Path
from time import perf_counter
from typing import Any

from charlotte.sandbox.artifacts import ArtifactQuota, collect_artifact_manifest
from charlotte.sandbox.providers.base import (
    SandboxArtifactManifestItem,
    SandboxCommandRequest,
    SandboxCommandResult,
    SandboxFileEntry,
    SandboxFileRead,
    SandboxFileWrite,
    SandboxProvider,
    SandboxSessionHandle,
    SandboxSessionRequest,
    SandboxSnapshot,
)
from charlotte.sandbox.snapshots import snapshot_workspace


class LocalSandboxProvider(SandboxProvider):
    provider_name = "local"

    def __init__(self, *, root: Path, allowed_commands: list[list[str]], config: dict[str, Any] | None = None) -> None:
        self.root = root.resolve()
        self.allowed_commands = allowed_commands
        self.config = config or {}
        self.output_limit = int(self.config.get("output_preview_bytes") or 4_000)
        self.max_file_read_bytes = int(self.config.get("max_file_read_bytes") or 256_000)
        artifact_config = self.config.get("artifacts", {}) if isinstance(self.config.get("artifacts"), dict) else {}
        self.artifact_quota = ArtifactQuota(
            max_files=int(artifact_config.get("max_files") or 64),
            max_file_bytes=int(artifact_config.get("max_file_bytes") or 1_000_000),
            max_total_bytes=int(artifact_config.get("max_total_bytes") or 5_000_000),
            preview_bytes=int(artifact_config.get("preview_bytes") or 4_000),
        )
        self.root.mkdir(parents=True, exist_ok=True)

    def create_session(self, request: SandboxSessionRequest | str) -> SandboxSessionHandle:
        if isinstance(request, str):
            request = SandboxSessionRequest(session_id=request)
        session_root = self._safe_session_root(request.session_id)
        workspace_path = session_root / "workspace"
        artifacts_path = session_root / "artifacts"
        home_path = session_root / "home"
        workspace_path.mkdir(parents=True, exist_ok=True)
        artifacts_path.mkdir(parents=True, exist_ok=True)
        home_path.mkdir(parents=True, exist_ok=True)
        (home_path / ".cache").mkdir(parents=True, exist_ok=True)
        (session_root / "tmp").mkdir(parents=True, exist_ok=True)

        if request.copy_repo and request.source_repo_path is not None:
            self._copy_repo_to_workspace(request.source_repo_path.resolve(), workspace_path)

        return SandboxSessionHandle(
            session_id=request.session_id,
            root_path=session_root,
            workspace_path=workspace_path,
            artifacts_path=artifacts_path,
            home_path=home_path,
            capabilities=list(request.capabilities),
            config=request.config,
        )

    def run_command(
        self,
        handle: SandboxSessionHandle,
        command: SandboxCommandRequest | list[str],
    ) -> SandboxCommandResult:
        request = command if isinstance(command, SandboxCommandRequest) else SandboxCommandRequest(command=command)
        denial = self._deny_command_if_needed(handle, request)
        if denial is not None:
            return SandboxCommandResult(
                command=request.command,
                exit_code=-1,
                stdout_preview="",
                stderr_preview=denial,
                duration_ms=0,
                files_changed=[],
                artifacts_created=[],
                denied_reason=denial,
                cwd=request.cwd,
                env_summary={},
            )

        cwd = self._safe_workspace_path(handle, request.cwd)
        before_files = self._workspace_fingerprint(handle.workspace_path)
        env = self._build_env(handle, request)
        command_args = self._command_args(request)
        started = perf_counter()
        process: subprocess.Popen[str] | None = None
        timed_out = False
        stdout = ""
        stderr = ""
        exit_code = -1
        try:
            process = subprocess.Popen(
                command_args,
                cwd=cwd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                start_new_session=True,
            )
            stdout, stderr = process.communicate(timeout=max(1, request.timeout_ms / 1000))
            exit_code = process.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            if process is not None:
                self._kill_process_tree(process.pid)
                stdout, stderr = process.communicate()
            exit_code = -1
            stderr = (stderr + "\nSandbox command timed out.").strip()
        finally:
            duration_ms = int((perf_counter() - started) * 1000)

        after_files = self._workspace_fingerprint(handle.workspace_path)
        files_changed = sorted(path for path, digest in after_files.items() if before_files.get(path) != digest)
        artifacts_created = [item.relative_path for item in self.get_artifacts(handle)]
        return SandboxCommandResult(
            command=request.command,
            exit_code=exit_code,
            stdout_preview=stdout[: self.output_limit],
            stderr_preview=stderr[: self.output_limit],
            duration_ms=duration_ms,
            files_changed=files_changed,
            artifacts_created=artifacts_created,
            timed_out=timed_out,
            cwd=str(cwd.relative_to(handle.workspace_path)),
            env_summary=self._env_summary(env),
        )

    def read_file(self, handle: SandboxSessionHandle, relative_path: str) -> SandboxFileRead:
        path = self._safe_workspace_path(handle, relative_path)
        if path.is_symlink() or not path.is_file():
            raise RuntimeError("Sandbox read_file expects a regular file inside the workspace.")
        raw = path.read_bytes()
        binary = b"\0" in raw[:1024]
        preview_raw = raw[: self.max_file_read_bytes]
        return SandboxFileRead(
            relative_path=str(path.relative_to(handle.workspace_path)),
            content_preview="" if binary else preview_raw.decode("utf-8", errors="replace"),
            size_bytes=len(raw),
            truncated=len(raw) > self.max_file_read_bytes,
            binary=binary,
        )

    def write_file(self, handle: SandboxSessionHandle, relative_path: str, content: str) -> SandboxFileWrite:
        path = self._safe_workspace_path(handle, relative_path, allow_missing=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        raw = content.encode("utf-8")
        import hashlib

        return SandboxFileWrite(
            relative_path=str(path.relative_to(handle.workspace_path)),
            size_bytes=len(raw),
            content_hash=hashlib.sha256(raw).hexdigest(),
        )

    def list_files(self, handle: SandboxSessionHandle, relative_path: str = ".") -> list[SandboxFileEntry]:
        root = self._safe_workspace_path(handle, relative_path)
        if not root.exists():
            return []
        entries: list[SandboxFileEntry] = []
        for path in sorted(root.rglob("*") if root.is_dir() else [root]):
            if path.is_symlink():
                continue
            relative = str(path.relative_to(handle.workspace_path))
            size = path.stat().st_size if path.is_file() else 0
            binary = path.is_file() and b"\0" in path.read_bytes()[:1024]
            entries.append(SandboxFileEntry(relative_path=relative, size_bytes=size, is_dir=path.is_dir(), binary=binary))
        return entries

    def get_artifacts(self, handle: SandboxSessionHandle) -> list[SandboxArtifactManifestItem]:
        return collect_artifact_manifest(artifacts_path=handle.artifacts_path, quota=self.artifact_quota)

    def snapshot(self, handle: SandboxSessionHandle) -> SandboxSnapshot:
        return snapshot_workspace(session_root=handle.root_path, workspace_path=handle.workspace_path)

    def destroy(self, handle: SandboxSessionHandle) -> None:
        if bool(handle.config.get("preserve_session", False)):
            return
        shutil.rmtree(handle.root_path, ignore_errors=True)

    def _safe_session_root(self, session_id: str) -> Path:
        if "/" in session_id or "\\" in session_id or session_id in {"", ".", ".."}:
            raise RuntimeError("Invalid sandbox session id.")
        candidate = (self.root / session_id).resolve()
        if self.root not in candidate.parents and candidate != self.root:
            raise RuntimeError("Sandbox session root escape detected.")
        return candidate

    def _safe_workspace_path(self, handle: SandboxSessionHandle, relative_path: str, *, allow_missing: bool = False) -> Path:
        raw_path = Path(relative_path)
        if raw_path.is_absolute():
            raise RuntimeError("Absolute paths are not allowed inside the sandbox workspace.")
        candidate = (handle.workspace_path / raw_path).resolve(strict=not allow_missing)
        workspace_root = handle.workspace_path.resolve()
        if workspace_root not in candidate.parents and candidate != workspace_root:
            raise RuntimeError("Sandbox path escape detected.")
        if not allow_missing and candidate.is_symlink():
            raise RuntimeError("Symlink traversal is not allowed inside the sandbox workspace.")
        return candidate

    def _copy_repo_to_workspace(self, source_repo_path: Path, workspace_path: Path) -> None:
        ignore = shutil.ignore_patterns(".git", ".charlotte", "node_modules", ".next", ".venv", "__pycache__")
        for item in source_repo_path.iterdir():
            target = workspace_path / item.name
            if item.is_symlink():
                continue
            if item.is_dir():
                shutil.copytree(item, target, ignore=ignore, symlinks=False, dirs_exist_ok=True)
            elif item.is_file():
                shutil.copy2(item, target)

    def _deny_command_if_needed(self, handle: SandboxSessionHandle, request: SandboxCommandRequest) -> str | None:
        capabilities = set(handle.capabilities)
        if request.allow_shell and "run_shell" not in capabilities:
            return "run_shell capability is required for shell execution."
        if self._looks_like_test_command(request.command) and "run_tests" not in capabilities:
            return "run_tests capability is required for test execution."
        if self._looks_like_package_install(request.command) and "install_packages" not in capabilities:
            return "install_packages capability is required for package installation."
        if request.network_scope == "free":
            return "free network access is refused in Phase 08."
        if request.network_scope == "none" and self._looks_like_network_command(request.command):
            return "network_scope other than none is required for network-capable package commands."
        if self._python_guard_bypass_requested(request.command):
            return "Python sandbox guard bypass flags are refused."
        unsafe_argument = self._unsafe_path_argument(request.command[1:])
        if unsafe_argument:
            return f"Command argument path escape refused: {unsafe_argument}"
        if request.command not in self.allowed_commands and not request.allow_shell:
            first = request.command[0] if request.command else ""
            allowed_first_tokens = {item[0] for item in self.allowed_commands if item}
            if first not in allowed_first_tokens:
                return f"Command not allowed by sandbox templates: {request.command!r}"
        return None

    def _command_args(self, request: SandboxCommandRequest) -> list[str]:
        if request.allow_shell:
            return ["/bin/sh", "-lc", " ".join(request.command)]
        return request.command

    def _build_env(self, handle: SandboxSessionHandle, request: SandboxCommandRequest) -> dict[str, str]:
        allowlist = {"PATH", "LANG", "LC_ALL"}
        env = {key: value for key, value in os.environ.items() if key in allowlist}
        env["HOME"] = str(handle.home_path)
        env["TMPDIR"] = str(handle.root_path / "tmp")
        env["XDG_CACHE_HOME"] = str(handle.home_path / ".cache")
        env["PIP_CACHE_DIR"] = str(handle.home_path / ".cache" / "pip")
        env["npm_config_cache"] = str(handle.home_path / ".cache" / "npm")
        if self._is_python_command(request.command):
            guard_path = self._ensure_python_guard(handle, request.network_scope)
            env["PYTHONPATH"] = str(guard_path.parent)
        for key, value in request.env.items():
            if key in allowlist:
                env[key] = value
        return env

    def _env_summary(self, env: dict[str, str]) -> dict[str, Any]:
        return {
            "keys": sorted(env.keys()),
            "home_redirected": ".charlotte/sandboxes" in env.get("HOME", ""),
            "cache_redirected": ".charlotte/sandboxes" in env.get("XDG_CACHE_HOME", ""),
        }

    def _workspace_fingerprint(self, workspace_path: Path) -> dict[str, str]:
        import hashlib

        fingerprint: dict[str, str] = {}
        for path in workspace_path.rglob("*"):
            if path.is_symlink() or not path.is_file():
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            fingerprint[str(path.relative_to(workspace_path))] = digest
        return fingerprint

    def _kill_process_tree(self, pid: int) -> None:
        try:
            os.killpg(pid, signal.SIGKILL)
        except ProcessLookupError:
            return

    def _looks_like_test_command(self, command: list[str]) -> bool:
        joined = " ".join(command)
        return "pytest" in command or "vitest" in command or " test" in f" {joined} "

    def _looks_like_package_install(self, command: list[str]) -> bool:
        joined = " ".join(command)
        return any(token in joined for token in ("pip install", "npm install", "npm i ", "pnpm add", "uv add"))

    def _looks_like_network_command(self, command: list[str]) -> bool:
        if not command:
            return False
        if command[0] == "npm" and any(token in command[1:] for token in ("install", "i", "add", "view", "search", "audit", "outdated", "update", "publish")):
            return True
        if command[0] == "uv" and any(token in command[1:] for token in ("add", "pip", "sync", "lock", "publish")):
            return True
        if command[0] in {"pip", "curl", "wget"}:
            return True
        return False

    def _is_python_command(self, command: list[str]) -> bool:
        return bool(command) and Path(command[0]).name.startswith("python")

    def _python_guard_bypass_requested(self, command: list[str]) -> bool:
        if not self._is_python_command(command):
            return False
        return any(arg in {"-S", "-I"} for arg in command[1:])

    def _unsafe_path_argument(self, args: list[str]) -> str | None:
        for arg in args:
            if arg.startswith("-"):
                continue
            if arg.startswith("/") or arg.startswith("../") or "/../" in arg:
                return arg
        return None

    def _ensure_python_guard(self, handle: SandboxSessionHandle, network_scope: str) -> Path:
        guard_dir = handle.root_path / "python_guard"
        guard_dir.mkdir(parents=True, exist_ok=True)
        guard_path = guard_dir / "sitecustomize.py"
        allowed_write = [
            str(handle.workspace_path.resolve()),
            str(handle.artifacts_path.resolve()),
            str(handle.home_path.resolve()),
            str((handle.root_path / "tmp").resolve()),
        ]
        guard_path.write_text(_python_guard_source(allowed_write=allowed_write, network_scope=network_scope), encoding="utf-8")
        return guard_path


def _python_guard_source(*, allowed_write: list[str], network_scope: str) -> str:
    return f"""
import os
import sys
from pathlib import Path

_ALLOWED_WRITE = {json.dumps(allowed_write)}
_ALLOWED_READ = list(_ALLOWED_WRITE)
_ALLOWED_READ.extend(str(Path(item).resolve()) for item in sys.path if item)
_ALLOWED_READ.extend(
    str(Path(item).resolve())
    for item in {{
        sys.prefix,
        sys.base_prefix,
        sys.exec_prefix,
        str(Path(sys.executable).resolve().parent),
        "/System/Library",
        "/Library",
        "/usr/lib",
        "/usr/local",
        "/opt/homebrew",
    }}
    if item
)
_NETWORK_SCOPE = {network_scope!r}
_DEV_NULL = {{"/dev/null", "/private/dev/null"}}


def _resolve_path(value):
    if not isinstance(value, (str, bytes, os.PathLike)):
        return None
    raw = os.fspath(value)
    if not raw or raw.startswith("<"):
        return None
    try:
        path = Path(raw).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path
        return str(path.resolve())
    except Exception:
        return None


def _under(path, roots):
    return any(path == root or path.startswith(root + os.sep) for root in roots if root)


def _write_mode(mode):
    return any(marker in str(mode or "r") for marker in ("w", "a", "x", "+"))


def _audit(event, args):
    if event == "open":
        path = _resolve_path(args[0] if args else None)
        if path is None or path in _DEV_NULL:
            return
        mode = args[1] if len(args) > 1 else "r"
        if _write_mode(mode):
            if not _under(path, _ALLOWED_WRITE):
                raise PermissionError("Charlotte sandbox denied host write: " + path)
            return
        if not _under(path, _ALLOWED_READ):
            raise PermissionError("Charlotte sandbox denied host read: " + path)
    if _NETWORK_SCOPE == "none" and event in {{"socket.connect", "socket.bind", "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyname_ex"}}:
        raise PermissionError("Charlotte sandbox denied network operation: " + event)


sys.addaudithook(_audit)
""".lstrip()
