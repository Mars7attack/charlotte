from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from charlotte.artifacts.final_report import FinalReportService
from charlotte.metrics.collector import MetricsCollector
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import EventType, Run, RunStatus, Trigger, TriggerStatus, WorkflowAction
from charlotte.validation.contracts import RunFinalizationResult
from charlotte.validation.manager import ValidationManager
from charlotte.validation.stop_conditions import finalization_status_for_stop_reason, stop_reason_for_readiness


def now_utc() -> datetime:
    return datetime.now(UTC)


class RunFinalizationService:
    def __init__(
        self,
        *,
        session: Session,
        event_store: EventStore,
        validation_manager: ValidationManager,
        final_report_service: FinalReportService,
    ) -> None:
        self.session = session
        self.event_store = event_store
        self.validation_manager = validation_manager
        self.final_report_service = final_report_service

    def finalize(self, *, run: Run, workflow_action: WorkflowAction) -> RunFinalizationResult:
        readiness = self.validation_manager.evaluate_run(run.id)
        self.event_store.append_event(
            run_id=run.id,
            source_type="workflow_action",
            source_id=workflow_action.id,
            event_type=EventType.RUN_FINALIZATION_STARTED,
            summary="Run finalization started.",
            payload={
                "workflow_action_id": workflow_action.id,
                "readiness_status": readiness.readiness_status,
                "readiness_source_hash": readiness.source_hash,
                "can_finalize": readiness.can_finalize,
            },
        )

        if not readiness.can_finalize:
            stop_reason = stop_reason_for_readiness(readiness)
            run.status = RunStatus.RUNNING
            run.stop_reason = stop_reason
            run.final_summary = self._blocked_summary(readiness)
            result = RunFinalizationResult(
                run_id=run.id,
                workflow_action_id=workflow_action.id,
                generated_at=now_utc(),
                status=finalization_status_for_stop_reason(stop_reason),  # type: ignore[arg-type]
                stop_reason=stop_reason,
                readiness_status=readiness.readiness_status,
                readiness_source_hash=readiness.source_hash,
                final_summary=run.final_summary,
                export_refs=self._export_refs(run.id),
                blockers=readiness.blockers,
                warnings=readiness.warnings,
                source_refs=readiness.source_refs,
            )
            self.event_store.append_event(
                run_id=run.id,
                source_type="workflow_action",
                source_id=workflow_action.id,
                event_type=EventType.RUN_FINALIZATION_SKIPPED,
                summary=f"Run finalization blocked: {stop_reason}.",
                payload=result.model_dump(mode="json"),
            )
            return result

        try:
            report = self.final_report_service.generate(
                run=run,
                workflow_action=workflow_action,
                readiness=readiness,
            )
            metrics_result = MetricsCollector(self.session, event_store=self.event_store).materialize_run_snapshot(
                run.id,
                generated_by="run_finalization",
                emit_events=True,
            )
            export_refs = self._export_refs(run.id)
            run.status = RunStatus.COMPLETED
            run.stop_reason = "finalized"
            run.ended_at = now_utc()
            run.final_summary = (
                "Charlotte V1 finalized: required goals validated, core artifacts and exports available, "
                "and 07_final_report.md generated with source-bound evidence."
            )
            result = RunFinalizationResult(
                run_id=run.id,
                workflow_action_id=workflow_action.id,
                generated_at=now_utc(),
                status="finalized",
                stop_reason="finalized",
                readiness_status=readiness.readiness_status,
                readiness_source_hash=readiness.source_hash,
                final_report_artifact_id=report.artifact_id,
                final_report_version_id=report.artifact_version_id,
                final_summary=run.final_summary,
                export_refs={
                    **export_refs,
                    "metrics_snapshot": f"/runs/{run.id}/metrics/snapshots/{metrics_result.snapshot.id}",
                    "final_report": f"/runs/{run.id}/final-report",
                },
                blockers=[],
                warnings=readiness.warnings,
                source_refs=readiness.source_refs,
            )
        except Exception as exc:
            run.status = RunStatus.RUNNING
            run.stop_reason = "technical_blocker"
            run.final_summary = f"Run finalization failed during final report or export generation: {exc}"
            self._release_retry_dedupe(workflow_action)
            result = RunFinalizationResult(
                run_id=run.id,
                workflow_action_id=workflow_action.id,
                generated_at=now_utc(),
                status="failed",
                stop_reason="technical_blocker",
                readiness_status=readiness.readiness_status,
                readiness_source_hash=readiness.source_hash,
                final_summary=run.final_summary,
                export_refs=self._export_refs(run.id),
                blockers=[{"source_type": "workflow_action", "source_id": workflow_action.id, "reason": str(exc)}],
                warnings=readiness.warnings,
                source_refs=readiness.source_refs,
            )
            self.event_store.append_event(
                run_id=run.id,
                source_type="workflow_action",
                source_id=workflow_action.id,
                event_type=EventType.RUN_FINALIZATION_FAILED,
                summary="Run finalization failed.",
                payload=result.model_dump(mode="json"),
            )
            raise

        self.event_store.append_event(
            run_id=run.id,
            source_type="workflow_action",
            source_id=workflow_action.id,
            event_type=EventType.RUN_FINALIZATION_COMPLETED,
            summary="Run finalization completed.",
            payload=result.model_dump(mode="json"),
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="run",
            source_id=run.id,
            event_type=EventType.RUN_COMPLETED,
            summary="Run finalized.",
            payload={
                "run_id": run.id,
                "workflow_action_id": workflow_action.id,
                "stop_reason": run.stop_reason,
                "final_report_version_id": result.final_report_version_id,
            },
        )
        return result

    def _blocked_summary(self, readiness) -> str:
        reasons = [
            *[f"missing artifact {item}" for item in readiness.missing_artifacts],
            *[f"missing metric {item}" for item in readiness.missing_metrics],
            *[f"missing export {item}" for item in readiness.missing_exports],
            *[str(item.get("reason") or item.get("title") or item) for item in readiness.recommended_reviews],
            *[str(item.get("reason") or item.get("title") or item) for item in readiness.recommended_arbitrations],
            *[str(item.get("title") or item.get("blocker") or item) for item in readiness.blockers],
        ]
        if not reasons:
            reasons = [f"readiness_status={readiness.readiness_status}"]
        return "Run finalization blocked: " + "; ".join(reasons[:8])

    def _release_retry_dedupe(self, workflow_action: WorkflowAction) -> None:
        workflow_action.dedupe_key = f"{workflow_action.dedupe_key}:failed:{int(now_utc().timestamp())}"
        if workflow_action.trigger_id:
            trigger = self.session.get(Trigger, workflow_action.trigger_id)
            if trigger is not None:
                trigger.status = TriggerStatus.OPEN
                trigger.resolved_at = None

    def _export_refs(self, run_id: str) -> dict[str, str]:
        return {
            "metrics_report": f"/runs/{run_id}/exports/metrics-report",
            "timeline_export": f"/runs/{run_id}/exports/timeline",
            "decision_log": f"/runs/{run_id}/exports/decision-log",
            "second_brain_candidates": f"/runs/{run_id}/exports/second-brain-candidates",
            "artifact_bundle_manifest": f"/runs/{run_id}/exports/artifact-bundle-manifest",
            "artifact_bundle": f"/runs/{run_id}/exports/artifact-bundle",
            "metrics_csv": f"/runs/{run_id}/exports/metrics-csv",
            "run_json": f"/runs/{run_id}/exports/run-json",
        }
