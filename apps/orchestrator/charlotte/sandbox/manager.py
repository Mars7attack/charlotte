from __future__ import annotations

from charlotte.config.settings import Settings
from charlotte.sandbox.providers.base import (
    SandboxArtifactManifestItem,
    SandboxCommandRequest,
    SandboxCommandResult,
    SandboxFileEntry,
    SandboxFileRead,
    SandboxFileWrite,
    SandboxSessionHandle,
    SandboxSessionRequest,
    SandboxSnapshot,
)
from charlotte.sandbox.providers.local import LocalSandboxProvider


class SandboxManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        config = settings.sandbox_config
        provider_name = str(config.get("provider") or settings.sandbox_provider or "local").strip()
        if provider_name != "local":
            raise RuntimeError(f"Unsupported sandbox provider for Phase 08: {provider_name}")
        self.provider = LocalSandboxProvider(
            root=settings.sandbox_root_path,
            allowed_commands=config.get("allowed_commands", []),
            config=config,
        )

    def create_session(self, request: SandboxSessionRequest | str) -> SandboxSessionHandle:
        return self.provider.create_session(request)

    def run_command(
        self,
        handle: SandboxSessionHandle,
        command: SandboxCommandRequest | list[str],
    ) -> SandboxCommandResult:
        return self.provider.run_command(handle, command)

    def run_smoke_command(self, handle: SandboxSessionHandle) -> SandboxCommandResult:
        command = self.settings.sandbox_config.get("allowed_commands", [])[0]
        return self.provider.run_command(
            handle,
            SandboxCommandRequest(
                command=command,
                reason="legacy sandbox smoke",
                allow_shell=False,
            ),
        )

    def read_file(self, handle: SandboxSessionHandle, relative_path: str) -> SandboxFileRead:
        return self.provider.read_file(handle, relative_path)

    def write_file(self, handle: SandboxSessionHandle, relative_path: str, content: str) -> SandboxFileWrite:
        return self.provider.write_file(handle, relative_path, content)

    def list_files(self, handle: SandboxSessionHandle, relative_path: str = ".") -> list[SandboxFileEntry]:
        return self.provider.list_files(handle, relative_path)

    def get_artifacts(self, handle: SandboxSessionHandle) -> list[SandboxArtifactManifestItem]:
        return self.provider.get_artifacts(handle)

    def snapshot(self, handle: SandboxSessionHandle) -> SandboxSnapshot:
        return self.provider.snapshot(handle)

    def destroy(self, handle: SandboxSessionHandle) -> None:
        if self.settings.sandbox_config.get("session", {}).get("destroy_on_completion", True):
            self.provider.destroy(handle)
