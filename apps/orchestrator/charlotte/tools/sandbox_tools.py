from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from charlotte.persistence.models import EventType, SandboxCommand, SandboxCommandStatus, SandboxSession, SandboxSessionStatus
from charlotte.sandbox.providers.base import SandboxCommandRequest, SandboxSessionRequest
from charlotte.tools.registry import ToolRegistry, ToolSpec
from charlotte.tools.tool_context import ToolContext


def register_sandbox_tools(registry: ToolRegistry) -> None:
    registry.register(
        ToolSpec(
            name="sandbox.create_session",
            input_schema={"type": "object"},
            output_contract="sandbox_session",
            required_capabilities=["write_workspace"],
            timeout_ms=5_000,
            preset="prototype",
            executor=create_session,
        )
    )
    registry.register(
        ToolSpec(
            name="sandbox.run_command",
            input_schema={"type": "object"},
            output_contract="sandbox_command",
            required_capabilities=["write_workspace"],
            timeout_ms=60_000,
            executor=run_command,
        )
    )
    registry.register(
        ToolSpec(
            name="sandbox.write_file",
            input_schema={"type": "object"},
            output_contract="sandbox_file_write",
            required_capabilities=["write_workspace"],
            timeout_ms=5_000,
            executor=write_file,
        )
    )
    registry.register(
        ToolSpec(
            name="sandbox.get_artifacts",
            input_schema={"type": "object"},
            output_contract="sandbox_artifact_manifest",
            required_capabilities=["read_artifacts"],
            timeout_ms=5_000,
            executor=get_artifacts,
        )
    )
    registry.register(
        ToolSpec(
            name="sandbox.snapshot",
            input_schema={"type": "object"},
            output_contract="sandbox_snapshot",
            required_capabilities=["read_artifacts"],
            timeout_ms=10_000,
            executor=snapshot,
        )
    )


def create_session(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    manager = _manager(context)
    capabilities = _granted_capabilities(context, payload.get("capabilities"))
    session_record = SandboxSession(
        run_id=context.run_id,
        workflow_action_id=context.workflow_action_id,
        goal_id=context.goal_id,
        agent_session_id=context.agent_session_id,
        provider=context.settings.sandbox_provider,
        status=SandboxSessionStatus.RUNNING,
        capabilities=capabilities,
        config={"provider": context.settings.sandbox_provider, **dict(payload.get("config") or {})},
        started_at=datetime.now(UTC),
    )
    context.session.add(session_record)
    context.session.flush()
    handle = manager.create_session(
        SandboxSessionRequest(
            session_id=session_record.id,
            run_id=context.run_id,
            workflow_action_id=context.workflow_action_id,
            agent_session_id=context.agent_session_id,
            goal_id=context.goal_id,
            capabilities=session_record.capabilities,
            workspace_mode=str(payload.get("workspace_mode") or "empty"),
            source_repo_path=context.settings.repo_root if payload.get("copy_repo") else None,
            copy_repo=bool(payload.get("copy_repo")),
            config=session_record.config,
        )
    )
    session_record.workspace_path = str(handle.workspace_path)
    session_record.artifacts_path = str(handle.artifacts_path)
    context.event_store.append_event(
        run_id=context.run_id,
        source_type="sandbox_session",
        source_id=session_record.id,
        event_type=EventType.SANDBOX_SESSION_CREATED,
        summary="Local sandbox session created.",
        payload={"sandbox_session_id": session_record.id, "provider": session_record.provider, "capabilities": session_record.capabilities},
    )
    return {
        "status": "completed",
        "summary": "sandbox session created",
        "sandbox_session_id": session_record.id,
        "workspace_path": session_record.workspace_path,
        "artifacts_path": session_record.artifacts_path,
    }


def run_command(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    manager = _manager(context)
    sandbox_session_id = str(payload.get("sandbox_session_id") or context.sandbox_session_id or "")
    session_record = context.session.get(SandboxSession, sandbox_session_id)
    if session_record is None:
        raise RuntimeError("sandbox_session_id is required.")
    handle = manager.create_session(
        SandboxSessionRequest(
            session_id=session_record.id,
            capabilities=[str(item) for item in session_record.capabilities],
            config={**dict(session_record.config or {}), "preserve_session": True},
        )
    )
    request = SandboxCommandRequest(
        command=[str(item) for item in payload.get("command", [])],
        cwd=str(payload.get("cwd") or "."),
        timeout_ms=int(payload.get("timeout_ms") or 30_000),
        allow_shell=bool(payload.get("allow_shell")),
        reason=str(payload.get("reason") or "sandbox command"),
        network_scope=str(payload.get("network_scope") or "none"),
    )
    result = manager.run_command(handle, request)
    status = SandboxCommandStatus.TIMED_OUT if result.timed_out else SandboxCommandStatus.COMPLETED
    if result.denied_reason:
        status = SandboxCommandStatus.DENIED
    elif result.exit_code != 0:
        status = SandboxCommandStatus.FAILED
    command_record = SandboxCommand(
        sandbox_session_id=session_record.id,
        tool_call_id=context.tool_call_id,
        command=" ".join(result.command),
        cwd=result.cwd,
        timeout_ms=request.timeout_ms,
        env_summary=result.env_summary,
        status=status,
        exit_code=result.exit_code,
        stdout_preview=result.stdout_preview,
        stderr_preview=result.stderr_preview,
        files_changed=result.files_changed,
        artifacts_created=result.artifacts_created,
        duration_ms=result.duration_ms,
    )
    context.session.add(command_record)
    context.session.flush()
    session_record.status = SandboxSessionStatus.FAILED if status in {SandboxCommandStatus.FAILED, SandboxCommandStatus.TIMED_OUT, SandboxCommandStatus.DENIED} else SandboxSessionStatus.RUNNING
    context.event_store.append_event(
        run_id=context.run_id,
        source_type="sandbox_command",
        source_id=command_record.id,
        event_type=EventType.SANDBOX_COMMAND_EXECUTED,
        summary="Sandbox command executed.",
        payload={
            "sandbox_session_id": session_record.id,
            "sandbox_command_id": command_record.id,
            "status": status.value,
            "exit_code": result.exit_code,
            "files_changed": result.files_changed,
            "artifacts_created": result.artifacts_created,
        },
    )
    return {
        "status": status.value,
        "summary": f"sandbox command {status.value}",
        "sandbox_session_id": session_record.id,
        "sandbox_command_id": command_record.id,
        "exit_code": result.exit_code,
        "stdout_preview": result.stdout_preview,
        "stderr_preview": result.stderr_preview,
        "files_changed": result.files_changed,
        "artifacts_created": result.artifacts_created,
    }


def write_file(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    manager = _manager(context)
    session_record = context.session.get(SandboxSession, str(payload.get("sandbox_session_id") or context.sandbox_session_id))
    if session_record is None:
        raise RuntimeError("sandbox_session_id is required.")
    handle = manager.create_session(SandboxSessionRequest(session_id=session_record.id, capabilities=session_record.capabilities, config={"preserve_session": True}))
    result = manager.write_file(handle, str(payload.get("path") or ""), str(payload.get("content") or ""))
    return {"status": "completed", "summary": f"wrote {result.relative_path}", "file": asdict(result)}


def get_artifacts(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    manager = _manager(context)
    session_record = context.session.get(SandboxSession, str(payload.get("sandbox_session_id") or context.sandbox_session_id))
    if session_record is None:
        raise RuntimeError("sandbox_session_id is required.")
    handle = manager.create_session(SandboxSessionRequest(session_id=session_record.id, capabilities=session_record.capabilities, config={"preserve_session": True}))
    manifest = manager.get_artifacts(handle)
    return {
        "status": "completed",
        "summary": f"{len(manifest)} artifact(s)",
        "sandbox_session_id": session_record.id,
        "manifest": [asdict(item) for item in manifest],
    }


def snapshot(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    manager = _manager(context)
    session_record = context.session.get(SandboxSession, str(payload.get("sandbox_session_id") or context.sandbox_session_id))
    if session_record is None:
        raise RuntimeError("sandbox_session_id is required.")
    handle = manager.create_session(SandboxSessionRequest(session_id=session_record.id, capabilities=session_record.capabilities, config={"preserve_session": True}))
    result = manager.snapshot(handle)
    session_record.snapshot_path = str(result.absolute_path)
    context.event_store.append_event(
        run_id=context.run_id,
        source_type="sandbox_session",
        source_id=session_record.id,
        event_type=EventType.SANDBOX_SNAPSHOT_CREATED,
        summary="Sandbox snapshot created.",
        payload={"sandbox_session_id": session_record.id, "snapshot_path": result.relative_path, "content_hash": result.content_hash},
    )
    return {
        "status": "completed",
        "summary": "snapshot created",
        "sandbox_session_id": session_record.id,
        "snapshot": {
            "relative_path": result.relative_path,
            "absolute_path": str(result.absolute_path),
            "content_hash": result.content_hash,
            "size_bytes": result.size_bytes,
        },
    }


def _granted_capabilities(context: ToolContext, requested: Any = None) -> list[str]:
    granted = {str(item) for item in context.granted_capabilities}
    if not granted:
        return []
    requested_values = {str(item) for item in requested or []}
    if not requested_values:
        return sorted(granted)
    return sorted(granted & requested_values)


def _manager(context: ToolContext):
    if context.sandbox_manager is None:
        raise RuntimeError("ToolContext.sandbox_manager is required for sandbox tools.")
    return context.sandbox_manager
