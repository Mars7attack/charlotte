from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.idempotency import stable_hash
from charlotte.context.contracts import ArtifactSummaryPayload, ContextCompressionReport, WorkSessionSummaryPayload
from charlotte.context.state_digest import StateDigestService
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    AgentSession,
    Artifact,
    ArtifactVersion,
    Discussion,
    EventType,
    RoleSnapshot,
    RoleSnapshotRole,
    Run,
    StateDigest,
    WorkSession,
    WorkflowAction,
)
from charlotte.second_brain.store import SecondBrainStore


def now_utc() -> datetime:
    return datetime.now(UTC)


def _bounded_text(value: Any, *, max_length: int) -> str:
    text = str(value or "").strip()
    if len(text) <= max_length:
        return text
    return text[: max_length - 16].rstrip() + f"...[{len(text) - max_length + 16} more]"


class ContextCompressor:
    def __init__(
        self,
        *,
        session: Session,
        event_store: EventStore,
        store: SecondBrainStore,
    ) -> None:
        self.session = session
        self.event_store = event_store
        self.store = store
        self.state_digest_service = StateDigestService(session=session, event_store=event_store)

    def execute(self, action: WorkflowAction) -> dict[str, Any]:
        mode = str(action.input_payload.get("mode") or "state_digest")
        run = self.session.get(Run, action.run_id)
        if run is None:
            raise RuntimeError(f"Run {action.run_id} not found.")
        self.event_store.append_event(
            run_id=run.id,
            source_type="context_compression",
            source_id=action.id,
            event_type=EventType.CONTEXT_COMPRESSION_STARTED,
            summary=f"Context compression started in mode {mode}.",
            payload={"workflow_action_id": action.id, "mode": mode},
        )
        if mode == "state_digest":
            return self._compress_state_digest(run=run, action=action)
        if mode == "role_snapshot":
            return self._compress_role_snapshots(run=run, action=action)
        if mode == "work_session_summary":
            return self._compress_work_session_summary(run=run, action=action)
        if mode == "discussion_summary":
            return self._compress_discussion_summary(run=run, action=action)
        if mode == "artifact_summary":
            return self._compress_artifact_summary(run=run, action=action)
        return self._compress_state_digest(run=run, action=action)

    def _compress_state_digest(self, *, run: Run, action: WorkflowAction) -> dict[str, Any]:
        digest, reused = self.state_digest_service.create_or_supersede(
            run=run,
            workflow_action_id=action.id,
            trigger_id=action.trigger_id,
            goal_id=str(action.input_payload.get("goal_id")) if action.input_payload.get("goal_id") else None,
        )
        report = ContextCompressionReport(
            run_id=run.id,
            mode="state_digest",
            status="skipped" if reused else "created",
            reused=reused,
            source_hash=digest.source_hash,
            state_digest_id=digest.id,
            role_snapshot_ids=[],
            summary_refs=[],
            warnings=[],
            source_refs=digest.source_refs,
        ).model_dump(mode="json")
        self.event_store.append_event(
            run_id=run.id,
            source_type="context_compression",
            source_id=action.id,
            event_type=EventType.CONTEXT_COMPRESSION_SKIPPED if reused else EventType.CONTEXT_COMPRESSION_COMPLETED,
            summary="State digest reused." if reused else "State digest created by context compression.",
            payload={"workflow_action_id": action.id, "state_digest_id": digest.id, "reused": reused},
        )
        return report

    def _compress_role_snapshots(self, *, run: Run, action: WorkflowAction) -> dict[str, Any]:
        source_hash = stable_hash(
            {
                "decisions": [decision.id for decision in run.decisions[-5:]],
                "artifacts": [artifact.id for artifact in run.artifacts[-5:]],
                "goals": [goal.id for goal in run.goals[-5:]],
            }
        )
        roles = [RoleSnapshotRole.PROJECT_DIRECTOR, RoleSnapshotRole.CONTROL_PLANE]
        snapshot_ids: list[str] = []
        for role in roles:
            current = self.session.scalar(
                select(RoleSnapshot)
                .where(RoleSnapshot.run_id == run.id, RoleSnapshot.role == role, RoleSnapshot.is_current.is_(True))
                .order_by(RoleSnapshot.created_at.desc(), RoleSnapshot.id.desc())
            )
            if current is not None and current.source_hash == source_hash:
                snapshot_ids.append(current.id)
                continue
            if current is not None:
                current.is_current = False
                current.superseded_at = now_utc()
                self.event_store.append_event(
                    run_id=run.id,
                    source_type="role_snapshot",
                    source_id=current.id,
                    event_type=EventType.ROLE_SNAPSHOT_SUPERSEDED,
                    summary=f"Role snapshot superseded for {role.value}.",
                    payload={"role_snapshot_id": current.id, "role": role.value},
                )
            content = {
                "role": role.value,
                "current_goal_ids": [goal.id for goal in run.goals if goal.status.value in {"in_progress", "blocked", "needs_review"}],
                "current_decision_ids": [decision.id for decision in run.decisions if decision.status.value == "validated"],
                "current_artifact_ids": [artifact.id for artifact in run.artifacts if artifact.status.value != "superseded"],
                "blockers": [goal.blockers for goal in run.goals if goal.blockers],
                "obsolete_context_to_ignore": [decision.id for decision in run.decisions if decision.status.value in {"superseded", "deprecated"}],
            }
            snapshot = RoleSnapshot(
                run_id=run.id,
                role=role,
                content=content,
                source_refs=[{"source_type": "workflow_action", "source_id": action.id}],
                source_hash=source_hash,
                contract_version="phase07.v1",
                is_current=True,
                token_estimate=max(1, len(str(content)) // 4),
                supersedes_snapshot_id=current.id if current else None,
            )
            self.session.add(snapshot)
            self.session.flush()
            self.event_store.append_event(
                run_id=run.id,
                source_type="role_snapshot",
                source_id=snapshot.id,
                event_type=EventType.ROLE_SNAPSHOT_CREATED,
                summary=f"Role snapshot created for {role.value}.",
                payload={"role_snapshot_id": snapshot.id, "role": role.value},
            )
            snapshot_ids.append(snapshot.id)
        report = ContextCompressionReport(
            run_id=run.id,
            mode="role_snapshot",
            status="created",
            reused=False,
            source_hash=source_hash,
            state_digest_id=None,
            role_snapshot_ids=snapshot_ids,
            summary_refs=[],
            warnings=[],
            source_refs=[],
        ).model_dump(mode="json")
        self.event_store.append_event(
            run_id=run.id,
            source_type="context_compression",
            source_id=action.id,
            event_type=EventType.CONTEXT_COMPRESSION_COMPLETED,
            summary="Role snapshots compressed.",
            payload={"workflow_action_id": action.id, "role_snapshot_ids": snapshot_ids},
        )
        return report

    def _compress_work_session_summary(self, *, run: Run, action: WorkflowAction) -> dict[str, Any]:
        work_session_id = str(action.input_payload.get("source_id") or action.input_payload.get("work_session_id") or "")
        work_session = self.session.get(WorkSession, work_session_id) if work_session_id else None
        if work_session is None:
            work_session = run.work_sessions[-1] if run.work_sessions else None
        if work_session is None:
            raise RuntimeError("No work session available for compression.")
        source_hash = stable_hash({"work_session_id": work_session.id, "summary": work_session.summary, "rollup_report": work_session.rollup_report})
        payload = WorkSessionSummaryPayload(
            work_session_id=work_session.id,
            domain=work_session.domain,
            session_type=work_session.session_type,
            summary=work_session.summary,
            blockers=[str(item.get("label") or item) for item in (work_session.rollup_report or {}).get("blockers", [])],
            decisions_referenced=[str(item.get("decision_id")) for item in (work_session.rollup_report or {}).get("decisions_proposed", []) if item.get("decision_id")],
            source_refs=[],
        ).model_dump(mode="json")
        self.event_store.append_event(
            run_id=run.id,
            source_type="work_session",
            source_id=work_session.id,
            event_type=EventType.WORK_SESSION_SUMMARY_CREATED,
            summary="Work session summary created.",
            payload=payload,
        )
        return ContextCompressionReport(
            run_id=run.id,
            mode="work_session_summary",
            status="created",
            reused=False,
            source_hash=source_hash,
            state_digest_id=None,
            role_snapshot_ids=[],
            summary_refs=[f"work_session:{work_session.id}"],
            warnings=[],
            source_refs=[],
        ).model_dump(mode="json")

    def _compress_discussion_summary(self, *, run: Run, action: WorkflowAction) -> dict[str, Any]:
        discussion_id = str(action.input_payload.get("source_id") or action.input_payload.get("discussion_id") or "")
        discussion = self.session.get(Discussion, discussion_id) if discussion_id else None
        if discussion is None:
            discussion = run.discussions[-1] if run.discussions else None
        if discussion is None:
            raise RuntimeError("No discussion available for compression.")
        source_hash = stable_hash({"discussion_id": discussion.id, "summary": discussion.summary, "objective": discussion.objective})
        self.event_store.append_event(
            run_id=run.id,
            source_type="discussion",
            source_id=discussion.id,
            event_type=EventType.DISCUSSION_SUMMARY_CREATED,
            summary="Discussion summary created.",
            payload={"discussion_id": discussion.id, "summary": discussion.summary},
        )
        return ContextCompressionReport(
            run_id=run.id,
            mode="discussion_summary",
            status="created",
            reused=False,
            source_hash=source_hash,
            state_digest_id=None,
            role_snapshot_ids=[],
            summary_refs=[f"discussion:{discussion.id}"],
            warnings=[],
            source_refs=[],
        ).model_dump(mode="json")

    def _compress_artifact_summary(self, *, run: Run, action: WorkflowAction) -> dict[str, Any]:
        artifact_version_id = str(action.input_payload.get("source_id") or action.input_payload.get("artifact_version_id") or "")
        version = self.session.get(ArtifactVersion, artifact_version_id) if artifact_version_id else None
        if version is None:
            artifact = run.artifacts[-1] if run.artifacts else None
            version = artifact.current_version if artifact and artifact.current_version else None
        if version is None:
            raise RuntimeError("No artifact version available for compression.")
        artifact = self.session.get(Artifact, version.artifact_id)
        source_hash = stable_hash({"artifact_version_id": version.id, "summary": version.summary, "source_hash": version.source_hash})
        payload = ArtifactSummaryPayload(
            artifact_id=artifact.id if artifact else version.artifact_id,
            artifact_version_id=version.id,
            artifact_key=artifact.artifact_key if artifact else "artifact",
            status=artifact.status.value if artifact else "reviewed",
            readiness=_bounded_text(
                (version.readiness_payload or {}).get("summary") or version.summary,
                max_length=240,
            ),
            gaps=[str(item) for item in (version.gap_payload or {}).get("gaps", [])],
            decisions_referenced=[str(item.get("decision_id")) for item in version.source_refs if isinstance(item, dict) and item.get("source_type") == "decision"],
            source_refs=[],
        ).model_dump(mode="json")
        self.event_store.append_event(
            run_id=run.id,
            source_type="artifact_version",
            source_id=version.id,
            event_type=EventType.ARTIFACT_SUMMARY_CREATED,
            summary="Artifact summary created.",
            payload=payload,
        )
        return ContextCompressionReport(
            run_id=run.id,
            mode="artifact_summary",
            status="created",
            reused=False,
            source_hash=source_hash,
            state_digest_id=None,
            role_snapshot_ids=[],
            summary_refs=[f"artifact_version:{version.id}"],
            warnings=[],
            source_refs=[],
        ).model_dump(mode="json")
