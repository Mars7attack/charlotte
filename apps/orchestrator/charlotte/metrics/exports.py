from __future__ import annotations

import csv
import io
import json
from datetime import UTC, datetime
from typing import Any

from fastapi.encoders import jsonable_encoder
from sqlalchemy import select
from sqlalchemy.inspection import inspect as sa_inspect
from sqlalchemy.orm import Session, selectinload

from charlotte.artifacts.idempotency import stable_hash
from charlotte.metrics.calculators import status_value
from charlotte.metrics.collector import MetricsCollector
from charlotte.metrics.contracts import (
    AUDIT_EVENT_TYPES,
    ArtifactBundleExport,
    ArtifactBundleManifestExport,
    DecisionLogExport,
    MetricsReportExport,
    RunJsonExport,
    SecondBrainCandidatesExport,
    TimelineExport,
)
from charlotte.metrics.snapshots import MetricsSnapshotStore
from charlotte.persistence.models import (
    Artifact,
    ArtifactVersion,
    Decision,
    Event,
    Goal,
    KnowledgeAtom,
    MetricsSnapshot,
    Run,
    SecondBrainNote,
    SecondBrainUpdate,
    WorkflowAction,
)


MAX_STRING_LENGTH = 2000
MAX_LIST_ITEMS = 120
MAX_DICT_ITEMS = 120
MAX_EXPORT_ROWS = 1000
SECRET_KEY_MARKERS = ("secret", "token", "password", "authorization", "api_key", "apikey", "key")


def now_utc() -> datetime:
    return datetime.now(UTC)


def model_to_dict(model: Any) -> dict[str, Any]:
    return jsonable_encoder(
        {
            attr.columns[0].name: getattr(model, attr.key)
            for attr in sa_inspect(model.__class__).column_attrs
        }
    )


def redact_payload(value: Any, *, depth: int = 0) -> Any:
    if depth > 8:
        return {"truncated": True, "reason": "max_depth"}
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for index, (key, item) in enumerate(value.items()):
            if index >= MAX_DICT_ITEMS:
                redacted["truncated_items"] = len(value) - MAX_DICT_ITEMS
                break
            lower_key = str(key).lower()
            if _is_secret_field(lower_key, item):
                redacted[str(key)] = "[REDACTED]"
                continue
            redacted[str(key)] = redact_payload(item, depth=depth + 1)
        return redacted
    if isinstance(value, list):
        redacted_items = [redact_payload(item, depth=depth + 1) for item in value[:MAX_LIST_ITEMS]]
        if len(value) > MAX_LIST_ITEMS:
            redacted_items.append({"truncated_items": len(value) - MAX_LIST_ITEMS})
        return redacted_items
    if isinstance(value, str) and len(value) > MAX_STRING_LENGTH:
        return value[:MAX_STRING_LENGTH] + f"...[truncated {len(value) - MAX_STRING_LENGTH} chars]"
    return jsonable_encoder(value)


def _is_secret_field(lower_key: str, value: Any) -> bool:
    if not any(marker in lower_key for marker in SECRET_KEY_MARKERS):
        return False
    # Metrics exports must keep numeric token counters such as input_tokens.
    if "token" in lower_key and isinstance(value, int | float):
        return False
    return True


def extract_linked_ids(payload: Any) -> dict[str, list[str]]:
    linked: dict[str, list[str]] = {}

    def visit(value: Any, path: str) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                key_text = str(key)
                if key_text.endswith("_id") and isinstance(item, str):
                    linked.setdefault(key_text, []).append(item)
                elif key_text.endswith("_ids") and isinstance(item, list):
                    linked.setdefault(key_text, []).extend(str(entry) for entry in item if isinstance(entry, str))
                visit(item, f"{path}.{key_text}" if path else key_text)
        elif isinstance(value, list):
            for item in value:
                visit(item, path)

    visit(payload, "")
    return {key: sorted(set(values)) for key, values in linked.items()}


class RunExportService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.collector = MetricsCollector(session)
        self.snapshots = MetricsSnapshotStore(session)

    def metrics_report(self, run_id: str) -> dict[str, Any]:
        snapshot = self.snapshots.get_current(run_id=run_id, scope_type="run", scope_id=run_id)
        metrics = self._snapshot_metrics(snapshot) if snapshot is not None else self.collector.collect_run(run_id).model_dump(mode="json")
        sections = {
            "totals": metrics.get("totals", {}),
            "model_metrics": metrics.get("model_metrics", {}),
            "tool_metrics": metrics.get("tool_metrics", {}),
            "sandbox_metrics": metrics.get("sandbox_metrics", {}),
            "agent_metrics": metrics.get("agent_metrics", {}),
            "goal_metrics": metrics.get("goal_metrics", {}),
            "discussion_metrics": metrics.get("discussion_metrics", {}),
            "artifact_metrics": metrics.get("artifact_metrics", {}),
            "decision_metrics": metrics.get("decision_metrics", {}),
            "contradiction_metrics": metrics.get("contradiction_metrics", {}),
            "second_brain_metrics": metrics.get("second_brain_metrics", {}),
            "context_metrics": metrics.get("context_metrics", {}),
            "finalization_metrics": metrics.get("finalization_metrics", {}),
            "quality_signal": metrics.get("quality_signal", {}),
        }
        bounded_sections = {key: redact_payload(value) for key, value in sections.items()}
        warnings = list(metrics.get("warnings", []))
        for key, value in sections.items():
            warnings.extend(self._payload_bound_warnings(key, value))
        export = MetricsReportExport(
            run_id=run_id,
            generated_at=now_utc(),
            source_snapshot_id=snapshot.id if snapshot is not None else None,
            totals=bounded_sections["totals"],
            model_metrics=bounded_sections["model_metrics"],
            tool_metrics=bounded_sections["tool_metrics"],
            sandbox_metrics=bounded_sections["sandbox_metrics"],
            agent_metrics=bounded_sections["agent_metrics"],
            goal_metrics=bounded_sections["goal_metrics"],
            discussion_metrics=bounded_sections["discussion_metrics"],
            artifact_metrics=bounded_sections["artifact_metrics"],
            decision_metrics=bounded_sections["decision_metrics"],
            contradiction_metrics=bounded_sections["contradiction_metrics"],
            second_brain_metrics=bounded_sections["second_brain_metrics"],
            context_metrics=bounded_sections["context_metrics"],
            finalization_metrics=bounded_sections["finalization_metrics"],
            quality_signal=bounded_sections["quality_signal"],
            warnings=sorted(set(warnings)),
        )
        return export.model_dump(mode="json")

    def timeline_export(self, run_id: str, *, include_audit_events: bool = False) -> dict[str, Any]:
        events = self.session.scalars(
            select(Event)
            .where(Event.run_id == run_id)
            .order_by(Event.created_at.asc(), Event.id.asc())
            .limit(MAX_EXPORT_ROWS + 1)
        ).all()
        warnings = self._truncation_warnings("events", events)
        exported_events: list[dict[str, Any]] = []
        for event in events[:MAX_EXPORT_ROWS]:
            event_type = status_value(event.event_type)
            if not include_audit_events and event_type in AUDIT_EVENT_TYPES:
                continue
            redacted_payload = redact_payload(event.payload)
            exported_events.append(
                {
                    "event_id": event.id,
                    "event_type": event_type,
                    "summary": event.summary,
                    "source_type": event.source_type,
                    "source_id": event.source_id,
                    "linked_ids": extract_linked_ids(event.payload),
                    "timestamp": event.created_at.isoformat(),
                    "payload_summary": self._payload_summary(event.payload),
                    "payload": redacted_payload,
                }
            )
        export = TimelineExport(
            run_id=run_id,
            generated_at=now_utc(),
            include_audit_events=include_audit_events,
            event_count=len(exported_events),
            events=exported_events,
            warnings=warnings,
        )
        return export.model_dump(mode="json")

    def decision_log(self, run_id: str) -> dict[str, Any]:
        decisions = self.session.scalars(
            select(Decision).where(Decision.run_id == run_id).order_by(Decision.created_at.asc()).limit(MAX_EXPORT_ROWS + 1)
        ).all()
        warnings = self._truncation_warnings("decisions", decisions)
        export = DecisionLogExport(
            run_id=run_id,
            generated_at=now_utc(),
            decisions=[
                {
                    "decision_id": decision.id,
                    "title": decision.title,
                    "description": decision.description,
                    "status": status_value(decision.status),
                    "type": status_value(decision.decision_type),
                    "owner_agent_id": decision.owner_agent_id,
                    "rationale": decision.rationale,
                    "alternatives": redact_payload(decision.alternatives_considered),
                    "supersedes_decision_id": decision.supersedes_decision_id,
                    "linked_goals": redact_payload(decision.impacted_goals or ([] if decision.goal_id is None else [decision.goal_id])),
                    "linked_artifacts": redact_payload(decision.impacted_artifacts or []),
                    "linked_discussions": [decision.source_discussion_id] if decision.source_discussion_id else [],
                    "validated_at": decision.validated_at.isoformat() if decision.validated_at else None,
                    "created_at": decision.created_at.isoformat(),
                    "source_refs": redact_payload(
                        {
                            "workflow_action_id": decision.workflow_action_id,
                            "source_agent_session_id": decision.source_agent_session_id,
                            "source_work_session_id": decision.source_work_session_id,
                            "source_arbitration_agent_session_id": decision.source_arbitration_agent_session_id,
                        }
                    ),
                    "payload": redact_payload(decision.payload),
                    "arbitration_payload": redact_payload(decision.arbitration_payload),
                }
                for decision in decisions[:MAX_EXPORT_ROWS]
            ],
            warnings=warnings,
        )
        return export.model_dump(mode="json")

    def second_brain_candidates(self, run_id: str) -> dict[str, Any]:
        atoms = self.session.scalars(
            select(KnowledgeAtom).where(KnowledgeAtom.run_id == run_id).order_by(KnowledgeAtom.created_at.asc()).limit(MAX_EXPORT_ROWS + 1)
        ).all()
        updates = self.session.scalars(
            select(SecondBrainUpdate).where(SecondBrainUpdate.run_id == run_id).order_by(SecondBrainUpdate.created_at.asc()).limit(MAX_EXPORT_ROWS + 1)
        ).all()
        notes = self.session.scalars(
            select(SecondBrainNote).where(SecondBrainNote.run_id == run_id).order_by(SecondBrainNote.created_at.asc()).limit(MAX_EXPORT_ROWS + 1)
        ).all()
        warnings = [
            *self._truncation_warnings("knowledge_atoms", atoms),
            *self._truncation_warnings("second_brain_updates", updates),
            *self._truncation_warnings("second_brain_notes", notes),
        ]
        export = SecondBrainCandidatesExport(
            run_id=run_id,
            generated_at=now_utc(),
            knowledge_atoms=[
                {
                    **model_to_dict(atom),
                    "status": status_value(atom.status),
                    "atom_type": status_value(atom.atom_type),
                    "payload": redact_payload(atom.payload),
                    "source_refs": redact_payload(atom.source_refs),
                }
                for atom in atoms[:MAX_EXPORT_ROWS]
            ],
            updates=[
                {
                    **model_to_dict(update),
                    "status": status_value(update.status),
                    "ras_result": redact_payload(update.ras_result),
                    "dedupe_report": redact_payload(update.dedupe_report),
                    "write_report": redact_payload(update.write_report),
                }
                for update in updates[:MAX_EXPORT_ROWS]
            ],
            note_refs=[
                {
                    "note_id": note.id,
                    "note_key": note.note_key,
                    "note_type": note.note_type,
                    "status": note.status,
                    "file_path": note.file_path,
                    "summary": note.summary,
                    "source_refs": redact_payload(note.source_refs),
                }
                for note in notes[:MAX_EXPORT_ROWS]
            ],
            warnings=warnings,
        )
        return export.model_dump(mode="json")

    def artifact_bundle_manifest(self, run_id: str) -> dict[str, Any]:
        artifacts = self.session.scalars(
            select(Artifact)
            .where(Artifact.run_id == run_id)
            .options(selectinload(Artifact.current_version), selectinload(Artifact.versions))
            .order_by(Artifact.created_at.asc())
            .limit(MAX_EXPORT_ROWS + 1)
        ).all()
        warnings = self._truncation_warnings("artifacts", artifacts)
        export = ArtifactBundleManifestExport(
            run_id=run_id,
            generated_at=now_utc(),
            artifacts=[
                {
                    "artifact_id": artifact.id,
                    "artifact_key": artifact.artifact_key,
                    "canonical_key": artifact.canonical_key,
                    "artifact_type": status_value(artifact.artifact_type),
                    "status": status_value(artifact.status),
                    "current_version": self._artifact_version_manifest(artifact.current_version),
                    "version_count": len(artifact.versions),
                    "source_refs": redact_payload(artifact.current_version.source_refs if artifact.current_version else []),
                    "summary": artifact.current_version.summary if artifact.current_version else None,
                    "api_ref": f"/runs/{run_id}/artifacts/{artifact.id}",
                }
                for artifact in artifacts[:MAX_EXPORT_ROWS]
            ],
            warnings=warnings,
        )
        return export.model_dump(mode="json")

    def metrics_csv(self, run_id: str) -> str:
        report = self.metrics_report(run_id)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["section", "key", "value"])
        for section in (
            "totals",
            "model_metrics",
            "tool_metrics",
            "sandbox_metrics",
            "agent_metrics",
            "goal_metrics",
            "artifact_metrics",
            "decision_metrics",
            "second_brain_metrics",
            "context_metrics",
            "finalization_metrics",
            "quality_signal",
        ):
            payload = report.get(section, {})
            if not isinstance(payload, dict):
                writer.writerow([section, "value", json.dumps(payload, sort_keys=True)])
                continue
            for index, (key, value) in enumerate(payload.items()):
                if index >= MAX_DICT_ITEMS:
                    writer.writerow([section, "truncated_keys", len(payload) - MAX_DICT_ITEMS])
                    break
                writer.writerow([section, str(key), json.dumps(redact_payload(value), sort_keys=True)])
        return output.getvalue()

    def run_json(self, run_id: str) -> dict[str, Any]:
        run = self.session.get(Run, run_id)
        if run is None:
            raise ValueError(f"Run not found: {run_id}")
        goals = self.session.scalars(
            select(Goal).where(Goal.run_id == run_id).order_by(Goal.created_at.asc()).limit(MAX_EXPORT_ROWS + 1)
        ).all()
        workflow_actions = self.session.scalars(
            select(WorkflowAction)
            .where(WorkflowAction.run_id == run_id)
            .order_by(WorkflowAction.created_at.asc())
            .limit(MAX_EXPORT_ROWS + 1)
        ).all()
        artifacts = self.session.scalars(
            select(Artifact)
            .where(Artifact.run_id == run_id)
            .options(selectinload(Artifact.current_version), selectinload(Artifact.versions))
            .order_by(Artifact.created_at.asc())
            .limit(MAX_EXPORT_ROWS + 1)
        ).all()
        snapshot = self.snapshots.get_current(run_id=run_id, scope_type="run", scope_id=run_id)
        warnings = [
            *self._truncation_warnings("goals", goals),
            *self._truncation_warnings("workflow_actions", workflow_actions),
            *self._truncation_warnings("artifacts", artifacts),
        ]
        export = RunJsonExport(
            run_id=run_id,
            generated_at=now_utc(),
            run=redact_payload(model_to_dict(run)),
            goals=[
                {
                    **redact_payload(model_to_dict(goal)),
                    "status": status_value(goal.status),
                    "priority": status_value(goal.priority),
                }
                for goal in goals[:MAX_EXPORT_ROWS]
            ],
            workflow_actions=[
                {
                    **redact_payload(model_to_dict(action)),
                    "status": status_value(action.status),
                    "action_type": status_value(action.action_type),
                }
                for action in workflow_actions[:MAX_EXPORT_ROWS]
            ],
            artifacts=[
                {
                    **redact_payload(model_to_dict(artifact)),
                    "status": status_value(artifact.status),
                    "artifact_type": status_value(artifact.artifact_type),
                    "current_version": self._artifact_version_manifest(artifact.current_version),
                    "version_count": len(artifact.versions),
                }
                for artifact in artifacts[:MAX_EXPORT_ROWS]
            ],
            metrics_snapshot=self._snapshot_payload(snapshot) if snapshot is not None else None,
            warnings=warnings,
        )
        return export.model_dump(mode="json")

    def artifact_bundle(self, run_id: str) -> dict[str, Any]:
        artifacts = self.session.scalars(
            select(Artifact)
            .where(Artifact.run_id == run_id)
            .options(selectinload(Artifact.current_version), selectinload(Artifact.versions))
            .order_by(Artifact.created_at.asc())
            .limit(MAX_EXPORT_ROWS + 1)
        ).all()
        warnings = self._truncation_warnings("artifacts", artifacts)
        manifest = self.artifact_bundle_manifest(run_id)
        metrics_report = self.metrics_report(run_id)
        timeline = self.timeline_export(run_id)
        decision_log = self.decision_log(run_id)
        second_brain_candidates = self.second_brain_candidates(run_id)
        run_json = self.run_json(run_id)
        artifact_payloads = [
            {
                "artifact": {
                    **redact_payload(model_to_dict(artifact)),
                    "status": status_value(artifact.status),
                    "artifact_type": status_value(artifact.artifact_type),
                },
                "current_version": (
                    {
                        **self._artifact_version_manifest(artifact.current_version),
                        "structured_content": redact_payload(artifact.current_version.structured_payload),
                        "content_markdown": redact_payload(artifact.current_version.content),
                    }
                    if artifact.current_version is not None
                    else None
                ),
            }
            for artifact in artifacts[:MAX_EXPORT_ROWS]
        ]
        exports = {
            "metrics_report": metrics_report,
            "timeline": timeline,
            "decision_log": decision_log,
            "second_brain_candidates": second_brain_candidates,
            "run_json": run_json,
        }
        checksums = {
            "manifest": stable_hash(manifest),
            "artifacts": stable_hash(artifact_payloads),
            "metrics_report": stable_hash(metrics_report),
            "timeline": stable_hash(timeline),
            "decision_log": stable_hash(decision_log),
            "second_brain_candidates": stable_hash(second_brain_candidates),
            "run_json": stable_hash(run_json),
        }
        export = ArtifactBundleExport(
            run_id=run_id,
            generated_at=now_utc(),
            manifest=manifest,
            artifacts=artifact_payloads,
            exports=exports,
            checksums=checksums,
            warnings=sorted(set([*warnings, *manifest.get("warnings", [])])),
        )
        return export.model_dump(mode="json")

    def _snapshot_metrics(self, snapshot: MetricsSnapshot) -> dict[str, Any]:
        if isinstance(snapshot.metrics, dict):
            return snapshot.metrics
        if isinstance(snapshot.payload, dict):
            return snapshot.payload
        return {}

    def _snapshot_payload(self, snapshot: MetricsSnapshot) -> dict[str, Any]:
        return {
            **model_to_dict(snapshot),
            "metrics": redact_payload(self._snapshot_metrics(snapshot)),
        }

    def _payload_summary(self, payload: Any) -> dict[str, Any]:
        if isinstance(payload, dict):
            return {
                "keys": sorted(str(key) for key in list(payload.keys())[:20]),
                "linked_ids": extract_linked_ids(payload),
            }
        if isinstance(payload, list):
            return {"items": len(payload)}
        return {"type": type(payload).__name__}

    def _artifact_version_manifest(self, version: ArtifactVersion | None) -> dict[str, Any] | None:
        if version is None:
            return None
        return {
            "version_id": version.id,
            "version_number": version.version_number,
            "title": version.title,
            "content_hash": version.content_hash,
            "source_hash": version.source_hash,
            "contract_version": version.contract_version,
            "validation_status": status_value(version.validation_status) if version.validation_status else None,
            "readiness": redact_payload(version.readiness_payload),
            "gaps": redact_payload(version.gap_payload),
            "created_at": version.created_at.isoformat(),
        }

    def _truncation_warnings(self, label: str, rows: list[Any]) -> list[str]:
        if len(rows) <= MAX_EXPORT_ROWS:
            return []
        return [f"{label}_truncated_to_{MAX_EXPORT_ROWS}"]

    def _payload_bound_warnings(self, label: str, value: Any) -> list[str]:
        warnings: list[str] = []

        def visit(item: Any, path: str, depth: int) -> None:
            if depth > 8:
                warnings.append(f"{path}_truncated_to_depth_8")
                return
            if isinstance(item, dict):
                if len(item) > MAX_DICT_ITEMS:
                    warnings.append(f"{path}_truncated_to_{MAX_DICT_ITEMS}_keys")
                for key, child in list(item.items())[:MAX_DICT_ITEMS]:
                    visit(child, f"{path}.{key}", depth + 1)
                return
            if isinstance(item, list):
                if len(item) > MAX_LIST_ITEMS:
                    warnings.append(f"{path}_truncated_to_{MAX_LIST_ITEMS}_items")
                for index, child in enumerate(item[:MAX_LIST_ITEMS]):
                    visit(child, f"{path}[{index}]", depth + 1)
                return
            if isinstance(item, str) and len(item) > MAX_STRING_LENGTH:
                warnings.append(f"{path}_truncated_to_{MAX_STRING_LENGTH}_chars")

        visit(value, label, 0)
        return warnings
