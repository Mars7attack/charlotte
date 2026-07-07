from __future__ import annotations

from charlotte.config.settings import get_settings
from charlotte.sandbox.manager import SandboxManager
from charlotte.sandbox.providers.base import SandboxCommandRequest, SandboxSessionRequest
from charlotte.sandbox.providers.local import LocalSandboxProvider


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


def test_local_sandbox_path_jail_refuses_escape(tmp_path) -> None:
    provider = LocalSandboxProvider(root=tmp_path, allowed_commands=[["python3"]])
    handle = provider.create_session(SandboxSessionRequest(session_id="jail", capabilities=["write_workspace"]))

    try:
        provider.write_file(handle, "../escape.txt", "nope")
    except RuntimeError as exc:
        assert "escape" in str(exc)
    else:
        raise AssertionError("Expected path escape refusal")


def test_local_sandbox_shell_requires_capability(tmp_path) -> None:
    provider = LocalSandboxProvider(root=tmp_path, allowed_commands=[["python3"]])
    handle = provider.create_session(SandboxSessionRequest(session_id="shell", capabilities=["write_workspace"]))

    result = provider.run_command(
        handle,
        SandboxCommandRequest(command=["echo", "hello"], allow_shell=True, reason="test"),
    )

    assert result.denied_reason == "run_shell capability is required for shell execution."


def test_local_sandbox_command_path_escape_argument_is_denied(tmp_path) -> None:
    provider = LocalSandboxProvider(root=tmp_path, allowed_commands=[["python3"]])
    handle = provider.create_session(SandboxSessionRequest(session_id="cmdescape", capabilities=["write_workspace"]))

    result = provider.run_command(
        handle,
        SandboxCommandRequest(command=["python3", "../outside.py"], reason="escape"),
    )

    assert result.denied_reason == "Command argument path escape refused: ../outside.py"


def test_local_sandbox_tests_and_installs_require_capabilities(tmp_path) -> None:
    provider = LocalSandboxProvider(root=tmp_path, allowed_commands=[["python3"], ["pip"]])
    handle = provider.create_session(SandboxSessionRequest(session_id="caps", capabilities=["write_workspace"]))

    test_result = provider.run_command(handle, SandboxCommandRequest(command=["python3", "-m", "pytest"], reason="test"))
    install_result = provider.run_command(handle, SandboxCommandRequest(command=["pip", "install", "x"], reason="install"))

    assert test_result.denied_reason == "run_tests capability is required for test execution."
    assert install_result.denied_reason == "install_packages capability is required for package installation."


def test_local_sandbox_env_is_allowlisted_and_home_redirected(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("CHARLOTTE_TEST_SECRET", "should-not-leak")
    provider = LocalSandboxProvider(root=tmp_path, allowed_commands=[["python3"]])
    handle = provider.create_session(SandboxSessionRequest(session_id="env", capabilities=["write_workspace"]))

    result = provider.run_command(
        handle,
        SandboxCommandRequest(
            command=["python3", "-c", "import os; print(os.getenv('CHARLOTTE_TEST_SECRET')); print(os.getenv('HOME'))"],
            reason="env check",
        ),
    )

    assert result.exit_code == 0
    assert "should-not-leak" not in result.stdout_preview
    assert str(handle.home_path) in result.stdout_preview
    assert "HOME" in result.env_summary["keys"]


def test_local_sandbox_artifacts_and_snapshot(tmp_path) -> None:
    provider = LocalSandboxProvider(root=tmp_path, allowed_commands=[["python3"]])
    handle = provider.create_session(SandboxSessionRequest(session_id="artifacts", capabilities=["write_workspace", "read_artifacts"]))
    provider.write_file(handle, "hello.py", "from pathlib import Path\nPath('../artifacts/out.txt').write_text('ok', encoding='utf-8')\n")

    result = provider.run_command(handle, SandboxCommandRequest(command=["python3", "hello.py"], reason="artifact"))
    manifest = provider.get_artifacts(handle)
    snapshot = provider.snapshot(handle)

    assert result.exit_code == 0
    assert [item.relative_path for item in manifest] == ["out.txt"]
    assert snapshot.absolute_path.exists()


def test_local_sandbox_python_guard_denies_host_read_and_write(tmp_path) -> None:
    secret = tmp_path / "host-secret.txt"
    secret.write_text("host-secret", encoding="utf-8")
    provider = LocalSandboxProvider(root=tmp_path / "sandboxes", allowed_commands=[["python3"]])
    handle = provider.create_session(SandboxSessionRequest(session_id="hostguard", capabilities=["write_workspace"]))

    read_result = provider.run_command(
        handle,
        SandboxCommandRequest(
            command=["python3", "-c", f"print(open({str(secret)!r}, encoding='utf-8').read())"],
            reason="host read should fail",
        ),
    )
    write_result = provider.run_command(
        handle,
        SandboxCommandRequest(
            command=["python3", "-c", f"open({str(tmp_path / 'escape.txt')!r}, 'w', encoding='utf-8').write('nope')"],
            reason="host write should fail",
        ),
    )

    assert read_result.exit_code != 0
    assert "Charlotte sandbox denied host read" in read_result.stderr_preview
    assert write_result.exit_code != 0
    assert "Charlotte sandbox denied host write" in write_result.stderr_preview
    assert not (tmp_path / "escape.txt").exists()


def test_local_sandbox_python_guard_denies_network_scope_none(tmp_path) -> None:
    provider = LocalSandboxProvider(root=tmp_path, allowed_commands=[["python3"]])
    handle = provider.create_session(SandboxSessionRequest(session_id="network", capabilities=["write_workspace"]))

    result = provider.run_command(
        handle,
        SandboxCommandRequest(
            command=[
                "python3",
                "-c",
                "import socket; socket.getaddrinfo('example.com', 80)",
            ],
            reason="network should fail",
            network_scope="none",
        ),
    )

    assert result.exit_code != 0
    assert "Charlotte sandbox denied network operation" in result.stderr_preview


def test_local_sandbox_package_network_commands_require_network_scope(tmp_path) -> None:
    provider = LocalSandboxProvider(root=tmp_path, allowed_commands=[["npm"]])
    handle = provider.create_session(SandboxSessionRequest(session_id="packagenetwork", capabilities=["write_workspace", "run_tests"]))

    result = provider.run_command(
        handle,
        SandboxCommandRequest(command=["npm", "view", "react", "version"], reason="package metadata", network_scope="none"),
    )

    assert result.denied_reason == "network_scope other than none is required for network-capable package commands."


def test_local_sandbox_artifact_quota_skips_oversized_files(tmp_path) -> None:
    provider = LocalSandboxProvider(
        root=tmp_path,
        allowed_commands=[["python3"]],
        config={"artifacts": {"max_files": 64, "max_file_bytes": 1, "max_total_bytes": 1, "preview_bytes": 10}},
    )
    handle = provider.create_session(SandboxSessionRequest(session_id="quota", capabilities=["write_workspace", "read_artifacts"]))
    (handle.artifacts_path / "too-large.txt").write_text("too large", encoding="utf-8")

    assert provider.get_artifacts(handle) == []
