from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from charlotte.artifacts.idempotency import stable_hash
from charlotte.metrics.exports import RunExportService, redact_payload
from charlotte.metrics.snapshots import MetricsSnapshotStore
from charlotte.persistence.models import (
    AgentSession,
    Artifact,
    Decision,
    Discussion,
    Event,
    KnowledgeAtom,
    RepoTask,
    Run,
    SandboxSession,
    SecondBrainUpdate,
    WorkflowAction,
)


MAX_SOURCE_ITEMS = 24


@dataclass(slots=True)
class FinalReportSourceBundle:
    payload: dict[str, Any]
    source_refs: list[dict[str, Any]]
    source_hash: str


def _bounded_text(value: Any, *, max_length: int = 900) -> str:
    text = str(value or "").strip()
    if len(text) <= max_length:
        return text
    omitted = len(text) - max_length
    suffix = f"...[truncated {omitted} chars]"
    if len(suffix) >= max_length:
        return text[:max_length]
    return text[: max_length - len(suffix)].rstrip() + suffix


def _source_ref(source_type: str, source_id: str, *, label: str, payload: Any, output_contract: str | None = None) -> dict[str, Any]:
    return {
        "source_type": source_type,
        "source_id": source_id,
        "output_contract": output_contract,
        "validation_status": None,
        "content_hash": stable_hash(redact_payload(payload)),
        "label": label[:180],
        "summary": _bounded_text(payload, max_length=600),
    }


def _stable_source_payload(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(key): _stable_source_payload(item)
            for key, item in value.items()
            if str(key) not in {"generated_at"}
        }
    if isinstance(value, list):
        return [_stable_source_payload(item) for item in value]
    return value


class FinalReportSourceResolver:
    def __init__(self, session: Session) -> None:
        self.session = session

    def resolve(self, run_id: str) -> FinalReportSourceBundle:
        run = self.session.get(Run, run_id)
        if run is None:
            raise ValueError(f"Run {run_id} not found.")
        artifacts = self.session.scalars(
            select(Artifact)
            .where(Artifact.run_id == run_id)
            .options(selectinload(Artifact.current_version), selectinload(Artifact.versions))
            .order_by(Artifact.created_at.asc())
        ).all()
        decisions = self.session.scalars(select(Decision).where(Decision.run_id == run_id).order_by(Decision.created_at.asc())).all()
        reviews = self.session.scalars(
            select(AgentSession)
            .where(AgentSession.run_id == run_id, AgentSession.output_contract == "review_report")
            .order_by(AgentSession.created_at.asc())
        ).all()
        discussions = self.session.scalars(select(Discussion).where(Discussion.run_id == run_id).order_by(Discussion.created_at.asc())).all()
        workflow_actions = self.session.scalars(
            select(WorkflowAction).where(WorkflowAction.run_id == run_id).order_by(WorkflowAction.created_at.asc())
        ).all()
        events = self.session.scalars(select(Event).where(Event.run_id == run_id).order_by(Event.created_at.asc(), Event.id.asc())).all()
        sandbox_sessions = self.session.scalars(
            select(SandboxSession).where(SandboxSession.run_id == run_id).order_by(SandboxSession.started_at.asc())
        ).all()
        repo_tasks = self.session.scalars(select(RepoTask).where(RepoTask.run_id == run_id).order_by(RepoTask.created_at.asc())).all()
        atoms = self.session.scalars(select(KnowledgeAtom).where(KnowledgeAtom.run_id == run_id).order_by(KnowledgeAtom.created_at.asc())).all()
        updates = self.session.scalars(
            select(SecondBrainUpdate).where(SecondBrainUpdate.run_id == run_id).order_by(SecondBrainUpdate.created_at.asc())
        ).all()
        metrics_snapshot = MetricsSnapshotStore(self.session).get_current(run_id=run_id, scope_type="run", scope_id=run_id)
        exports = RunExportService(self.session)
        metrics_report = exports.metrics_report(run_id)
        timeline_export = exports.timeline_export(run_id)
        decision_log = exports.decision_log(run_id)
        second_brain_candidates = exports.second_brain_candidates(run_id)

        payload = {
            "run": {
                "id": run.id,
                "title": run.title,
                "initial_prompt": _bounded_text(run.initial_prompt, max_length=1200),
                "global_goal": run.global_goal,
                "status": getattr(run.status, "value", run.status),
                "stop_reason": run.stop_reason,
            },
            "artifacts": [self._artifact_payload(artifact) for artifact in artifacts if artifact.current_version],
            "decisions": [self._decision_payload(decision) for decision in decisions],
            "reviews": [self._agent_session_payload(review) for review in reviews],
            "discussions": [self._discussion_payload(discussion) for discussion in discussions],
            "metrics_report": metrics_report,
            "timeline_export": {
                **timeline_export,
                "events": timeline_export.get("events", [])[:MAX_SOURCE_ITEMS],
            },
            "decision_log": decision_log,
            "second_brain_candidates": second_brain_candidates,
            "workflow_actions": [
                {
                    "id": action.id,
                    "action_type": getattr(action.action_type, "value", action.action_type),
                    "status": getattr(action.status, "value", action.status),
                    "reason": action.reason,
                    "output_payload": redact_payload(action.output_payload),
                }
                for action in workflow_actions[-MAX_SOURCE_ITEMS:]
            ],
            "sandbox_sessions": [
                {
                    "id": session.id,
                    "provider": session.provider,
                    "status": getattr(session.status, "value", session.status),
                    "status_reason": session.status_reason,
                }
                for session in sandbox_sessions[:MAX_SOURCE_ITEMS]
            ],
            "repo_tasks": [
                {
                    "id": task.id,
                    "target_type": task.target_type,
                    "status": task.status,
                    "diff_summary": task.diff_summary,
                    "github_pr_url": task.github_pr_url,
                }
                for task in repo_tasks[:MAX_SOURCE_ITEMS]
            ],
            "knowledge_atoms": [
                {
                    "id": atom.id,
                    "title": atom.title,
                    "status": getattr(atom.status, "value", atom.status),
                    "summary": atom.summary,
                }
                for atom in atoms[:MAX_SOURCE_ITEMS]
            ],
            "second_brain_updates": [
                {
                    "id": update.id,
                    "status": getattr(update.status, "value", update.status),
                    "created_notes": update.created_notes,
                    "updated_notes": update.updated_notes,
                    "warnings": update.warnings,
                }
                for update in updates[:MAX_SOURCE_ITEMS]
            ],
        }
        source_refs = [
            _source_ref("run", run.id, label=run.title, payload=payload["run"]),
            *[
                _source_ref(
                    "artifact",
                    artifact.id,
                    label=artifact.artifact_key,
                    payload=artifact.current_version.structured_payload if artifact.current_version else artifact.metadata_payload,
                    output_contract=artifact.current_version.contract_version if artifact.current_version else None,
                )
                for artifact in artifacts[:MAX_SOURCE_ITEMS]
                if artifact.current_version
            ],
            *[
                _source_ref("decision", decision.id, label=decision.title, payload=decision.payload or decision.rationale)
                for decision in decisions[:MAX_SOURCE_ITEMS]
            ],
            *[
                _source_ref("agent_session", review.id, label=review.review_kind or "review_report", payload=review.output_payload, output_contract=review.output_contract)
                for review in reviews[:MAX_SOURCE_ITEMS]
            ],
            *[
                _source_ref("discussion", discussion.id, label=discussion.title, payload=discussion.summary or discussion.decision_output)
                for discussion in discussions[:MAX_SOURCE_ITEMS]
            ],
        ]
        if metrics_snapshot is not None:
            source_refs.append(
                {
                    "source_type": "metrics_snapshot",
                    "source_id": metrics_snapshot.id,
                    "output_contract": metrics_snapshot.contract_version,
                    "validation_status": "current" if metrics_snapshot.is_current else "historical",
                    "content_hash": metrics_snapshot.source_hash,
                    "label": "Current run metrics snapshot",
                    "summary": "Source metrics snapshot for the final report.",
                }
            )
        source_refs.extend(
            _source_ref("event", event.id, label=getattr(event.event_type, "value", str(event.event_type)), payload=event.payload)
            for event in events[-8:]
        )
        source_hash = stable_hash(_stable_source_payload(payload))
        return FinalReportSourceBundle(payload=payload, source_refs=source_refs[:48], source_hash=source_hash)

    def _artifact_payload(self, artifact: Artifact) -> dict[str, Any]:
        version = artifact.current_version
        return {
            "artifact_id": artifact.id,
            "artifact_key": artifact.artifact_key,
            "artifact_type": getattr(artifact.artifact_type, "value", artifact.artifact_type),
            "status": getattr(artifact.status, "value", artifact.status),
            "version_id": version.id if version else None,
            "summary": version.summary if version else None,
            "structured_payload": redact_payload(version.structured_payload if version else {}),
            "readiness_payload": redact_payload(version.readiness_payload if version else {}),
            "gap_payload": redact_payload(version.gap_payload if version else {}),
        }

    def _decision_payload(self, decision: Decision) -> dict[str, Any]:
        return {
            "decision_id": decision.id,
            "title": decision.title,
            "status": getattr(decision.status, "value", decision.status),
            "rationale": decision.rationale,
            "alternatives": redact_payload(decision.alternatives_considered),
            "impacted_goals": decision.impacted_goals or [],
            "impacted_artifacts": decision.impacted_artifacts or [],
        }

    def _agent_session_payload(self, session: AgentSession) -> dict[str, Any]:
        return {
            "agent_session_id": session.id,
            "output_contract": session.output_contract,
            "review_kind": session.review_kind,
            "quality_signal": session.quality_signal,
            "summary": session.summary,
            "output_payload": redact_payload(session.output_payload),
        }

    def _discussion_payload(self, discussion: Discussion) -> dict[str, Any]:
        return {
            "discussion_id": discussion.id,
            "title": discussion.title,
            "status": getattr(discussion.status, "value", discussion.status),
            "summary": discussion.summary,
            "decision_output": redact_payload(discussion.decision_output),
        }
