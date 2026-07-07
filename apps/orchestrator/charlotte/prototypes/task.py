from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from charlotte.config.settings import Settings
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    EventType,
    SandboxArtifact,
    SandboxCommand,
    SandboxCommandStatus,
    SandboxSession,
    SandboxSessionStatus,
)
from charlotte.prototypes.reports import build_prototype_report
from charlotte.sandbox.manager import SandboxManager
from charlotte.sandbox.providers.base import SandboxCommandRequest, SandboxSessionRequest


class PrototypeTaskRunner:
    def __init__(self, *, session: Session, settings: Settings, event_store: EventStore) -> None:
        self.session = session
        self.settings = settings
        self.event_store = event_store
        self.sandbox_manager = SandboxManager(settings)

    def run(
        self,
        *,
        run_id: str,
        workflow_action_id: str | None,
        agent_session_id: str | None,
        goal_id: str | None,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        objective = str(payload.get("objective") or "Prototype task")
        capabilities = [str(item) for item in payload.get("capabilities", ["write_workspace", "run_tests", "read_artifacts"])]
        session_record = SandboxSession(
            run_id=run_id,
            workflow_action_id=workflow_action_id,
            goal_id=goal_id,
            agent_session_id=agent_session_id,
            provider=self.settings.sandbox_provider,
            status=SandboxSessionStatus.RUNNING,
            capabilities=capabilities,
            config={"provider": self.settings.sandbox_provider, "prototype": True},
            started_at=datetime.now(UTC),
        )
        self.session.add(session_record)
        self.session.flush()
        self.event_store.append_event(
            run_id=run_id,
            source_type="prototype_task",
            source_id=workflow_action_id,
            event_type=EventType.PROTOTYPE_TASK_STARTED,
            summary="Prototype task started.",
            payload={"workflow_action_id": workflow_action_id, "sandbox_session_id": session_record.id},
        )
        handle = self.sandbox_manager.create_session(
            SandboxSessionRequest(
                session_id=session_record.id,
                run_id=run_id,
                workflow_action_id=workflow_action_id,
                agent_session_id=agent_session_id,
                goal_id=goal_id,
                capabilities=capabilities,
                config={**session_record.config, "preserve_session": True},
            )
        )
        session_record.workspace_path = str(handle.workspace_path)
        session_record.artifacts_path = str(handle.artifacts_path)

        files_created: list[str] = []
        for file_payload in payload.get("files", []):
            if not isinstance(file_payload, dict):
                continue
            result = self.sandbox_manager.write_file(
                handle,
                str(file_payload.get("path") or ""),
                str(file_payload.get("content") or ""),
            )
            files_created.append(result.relative_path)

        command_records: list[dict[str, Any]] = []
        for command_payload in payload.get("commands", []):
            if not isinstance(command_payload, dict):
                continue
            result = self.sandbox_manager.run_command(
                handle,
                SandboxCommandRequest(
                    command=[str(item) for item in command_payload.get("command", [])],
                    cwd=str(command_payload.get("cwd") or "."),
                    timeout_ms=int(command_payload.get("timeout_ms") or 30_000),
                    allow_shell=bool(command_payload.get("allow_shell")),
                    reason=str(command_payload.get("reason") or objective),
                    network_scope=str(command_payload.get("network_scope") or "none"),
                ),
            )
            status = SandboxCommandStatus.TIMED_OUT if result.timed_out else SandboxCommandStatus.COMPLETED
            if result.denied_reason:
                status = SandboxCommandStatus.DENIED
            elif result.exit_code != 0:
                status = SandboxCommandStatus.FAILED
            command = SandboxCommand(
                sandbox_session_id=session_record.id,
                command=" ".join(result.command),
                cwd=result.cwd,
                timeout_ms=int(command_payload.get("timeout_ms") or 30_000),
                env_summary=result.env_summary,
                status=status,
                exit_code=result.exit_code,
                stdout_preview=result.stdout_preview,
                stderr_preview=result.stderr_preview,
                files_changed=result.files_changed,
                artifacts_created=result.artifacts_created,
                duration_ms=result.duration_ms,
                started_at=datetime.now(UTC),
                ended_at=datetime.now(UTC),
            )
            self.session.add(command)
            self.session.flush()
            command_records.append(
                {
                    "sandbox_command_id": command.id,
                    "command": command.command,
                    "status": command.status.value,
                    "exit_code": command.exit_code,
                    "stdout_preview": command.stdout_preview,
                    "stderr_preview": command.stderr_preview,
                    "files_changed": command.files_changed,
                    "artifacts_created": command.artifacts_created,
                }
            )
            self.event_store.append_event(
                run_id=run_id,
                source_type="sandbox_command",
                source_id=command.id,
                event_type=EventType.SANDBOX_COMMAND_EXECUTED,
                summary="Prototype sandbox command executed.",
                payload={"sandbox_session_id": session_record.id, "sandbox_command_id": command.id, "status": command.status.value},
            )

        manifest = [asdict(item) for item in self.sandbox_manager.get_artifacts(handle)]
        for item in manifest:
            artifact = SandboxArtifact(
                run_id=run_id,
                sandbox_session_id=session_record.id,
                sandbox_command_id=None,
                artifact_type="prototype",
                relative_path=str(item["relative_path"]),
                size_bytes=int(item["size_bytes"]),
                content_hash=str(item["content_hash"]),
                summary=str(item.get("preview") or item["mime_type"])[:1200],
            )
            self.session.add(artifact)
            self.session.flush()
            self.event_store.append_event(
                run_id=run_id,
                source_type="sandbox_artifact",
                source_id=artifact.id,
                event_type=EventType.SANDBOX_ARTIFACT_CREATED,
                summary=f"Prototype artifact collected: {artifact.relative_path}.",
                payload={"sandbox_session_id": session_record.id, "relative_path": artifact.relative_path},
            )

        snapshot = self.sandbox_manager.snapshot(handle)
        session_record.snapshot_path = str(snapshot.absolute_path)
        session_record.status = SandboxSessionStatus.COMPLETED
        session_record.ended_at = datetime.now(UTC)
        report = build_prototype_report(
            objective=objective,
            hypotheses=[str(item) for item in payload.get("hypotheses", [])],
            files_created=files_created,
            commands=command_records,
            artifacts=manifest,
            snapshot={
                "relative_path": snapshot.relative_path,
                "absolute_path": str(snapshot.absolute_path),
                "content_hash": snapshot.content_hash,
                "size_bytes": snapshot.size_bytes,
            },
            source_refs=[item for item in payload.get("source_refs", []) if isinstance(item, dict)],
        )
        self.event_store.append_event(
            run_id=run_id,
            source_type="prototype_task",
            source_id=workflow_action_id,
            event_type=EventType.PROTOTYPE_TASK_COMPLETED,
            summary="Prototype task completed.",
            payload={"workflow_action_id": workflow_action_id, "sandbox_session_id": session_record.id, "artifact_count": len(manifest)},
        )
        return {
            "status": "completed",
            "summary": "prototype task completed",
            "sandbox_session_id": session_record.id,
            "report": report,
        }
