from __future__ import annotations

from charlotte.config.settings import get_settings
from charlotte.sandbox.manager import SandboxManager


def test_local_sandbox_smoke_command_runs() -> None:
    settings = get_settings()
    manager = SandboxManager(settings)
    handle = manager.create_session("sandbox-smoke")
    try:
        result = manager.run_smoke_command(handle)
    finally:
        manager.destroy(handle)

    assert result.exit_code == 0
    assert "charlotte-sandbox-smoke" in result.stdout_preview
