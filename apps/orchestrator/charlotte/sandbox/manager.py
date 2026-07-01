from __future__ import annotations

from charlotte.config.settings import Settings
from charlotte.sandbox.providers.base import SandboxCommandResult, SandboxSessionHandle
from charlotte.sandbox.providers.local import LocalSandboxProvider


class SandboxManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        config = settings.sandbox_config
        self.provider = LocalSandboxProvider(
            root=settings.sandbox_root_path,
            allowed_commands=config.get("allowed_commands", []),
        )

    def create_session(self, session_id: str) -> SandboxSessionHandle:
        return self.provider.create_session(session_id)

    def run_smoke_command(self, handle: SandboxSessionHandle) -> SandboxCommandResult:
        command = self.settings.sandbox_config.get("allowed_commands", [])[0]
        return self.provider.run_command(handle, command)

    def destroy(self, handle: SandboxSessionHandle) -> None:
        if self.settings.sandbox_config.get("session", {}).get("destroy_on_completion", True):
            self.provider.destroy(handle)
