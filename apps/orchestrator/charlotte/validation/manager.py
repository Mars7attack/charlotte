from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from charlotte.metrics.exports import RunExportService
from charlotte.metrics.snapshots import MetricsSnapshotStore
from charlotte.persistence.models import (
    AgentSession,
    Artifact,
    Event,
    Goal,
    KnowledgeAtom,
    KnowledgeAtomStatus,
    MetricsSnapshot,
    Run,
)
from charlotte.validation.checks import (
    artifact_gap_labels,
    blocker_labels,
    critical_blockers,
    enum_value,
    has_meaningful_validation_criteria,
)
from charlotte.validation.contracts import (
    ArtifactReadinessItem,
    GoalReadinessItem,
    ValidationCheck,
    ValidationReadiness,
    ValidationSourceRef,
)
from charlotte.validation.readiness import CORE_EXPORTS, CORE_INPUT_ARTIFACT_KEYS, FINAL_REPORT_ARTIFACT_KEY, check, readiness_source_hash
from charlotte.validation.recommendations import arbitration_recommendation_for_goal, review_recommendation_for_goal


def now_utc() -> datetime:
    return datetime.now(UTC)


class ValidationManager:
    def __init__(self, session: Session) -> None:
        self.session = session

    def evaluate_run(self, run_id: str) -> ValidationReadiness:
        run = self.session.get(Run, run_id)
        if run is None:
            raise ValueError(f"Run {run_id} not found.")

        goals = self.session.scalars(select(Goal).where(Goal.run_id == run_id).order_by(Goal.created_at.asc())).all()
        artifacts = self.session.scalars(
            select(Artifact)
            .where(Artifact.run_id == run_id)
            .options(selectinload(Artifact.current_version), selectinload(Artifact.versions))
            .order_by(Artifact.created_at.asc())
        ).all()
        latest_events = self.session.scalars(
            select(Event).where(Event.run_id == run_id).order_by(Event.created_at.desc(), Event.id.desc()).limit(8)
        ).all()
        current_snapshot = MetricsSnapshotStore(self.session).get_current(run_id=run_id, scope_type="run", scope_id=run_id)

        checks: list[ValidationCheck] = []
        source_refs = self._source_refs(run=run, goals=goals, artifacts=artifacts, snapshot=current_snapshot, events=latest_events)
        required_goals = [goal for goal in goals if enum_value(goal.priority) == "required"]
        goal_items: list[GoalReadinessItem] = []
        missing_validation_criteria: list[dict[str, Any]] = []
        blockers: list[dict[str, Any]] = []
        recommended_reviews: list[dict[str, Any]] = []
        recommended_arbitrations: list[dict[str, Any]] = []

        for goal in goals:
            status = enum_value(goal.status)
            priority = enum_value(goal.priority)
            criteria = goal.validation_criteria or {}
            has_criteria = has_meaningful_validation_criteria(criteria)
            critical = critical_blockers(goal.blockers)
            if priority == "required" and not has_criteria:
                missing_validation_criteria.append(
                    {
                        "goal_id": goal.id,
                        "title": goal.title,
                        "reason": "required_goal_has_no_meaningful_validation_criteria",
                    }
                )
            for blocker in critical:
                blockers.append(
                    {
                        "source_type": "goal",
                        "source_id": goal.id,
                        "goal_id": goal.id,
                        "title": goal.title,
                        "blocker": blocker,
                    }
                )
            review = review_recommendation_for_goal(goal)
            if review is not None:
                recommended_reviews.append(review)
            arbitration = arbitration_recommendation_for_goal(goal)
            if arbitration is not None:
                recommended_arbitrations.append(arbitration)
            goal_items.append(
                GoalReadinessItem(
                    goal_id=goal.id,
                    title=goal.title,
                    priority=priority,
                    status=status,
                    has_validation_criteria=has_criteria,
                    criteria_keys=sorted(str(key) for key in criteria.keys()),
                    blockers=goal.blockers or [],
                    can_count_as_ready=status == "validated",
                )
            )

        required_validated = sum(1 for goal in required_goals if enum_value(goal.status) == "validated")
        required_blocked = sum(
            1
            for goal in required_goals
            if enum_value(goal.status) in {"blocked", "needs_input", "needs_review", "needs_arbitration"}
        )
        checks.append(
            check(
                "required_goals_validated",
                "passed" if required_goals and required_validated == len(required_goals) else "failed",
                f"{required_validated}/{len(required_goals)} required goals are validated.",
                severity="critical" if required_validated < len(required_goals) else "info",
            )
        )
        checks.append(
            check(
                "validation_criteria_present",
                "passed" if not missing_validation_criteria else "failed",
                "All required goals have validation criteria." if not missing_validation_criteria else "Some required goals miss validation criteria.",
                severity="high" if missing_validation_criteria else "info",
            )
        )

        artifact_items, missing_artifacts, artifact_gaps = self._artifact_readiness(artifacts)
        checks.append(
            check(
                "core_artifacts_present",
                "passed" if not missing_artifacts else "failed",
                "Core V1 artifacts are present." if not missing_artifacts else "Some core V1 artifacts are missing.",
                severity="critical" if missing_artifacts else "info",
                metadata={"missing_artifacts": missing_artifacts},
            )
        )

        missing_metrics: list[str] = []
        if current_snapshot is None:
            missing_metrics.append("current_run_metrics_snapshot")
        checks.append(
            check(
                "current_metrics_snapshot_present",
                "passed" if current_snapshot is not None else "failed",
                "Current run metrics snapshot is present." if current_snapshot is not None else "Current run metrics snapshot is missing.",
                severity="high" if current_snapshot is None else "info",
            )
        )

        missing_exports = self._missing_exports(run_id)
        checks.append(
            check(
                "core_exports_available",
                "passed" if not missing_exports else "failed",
                "Core exports are available." if not missing_exports else "Some core exports are unavailable.",
                severity="high" if missing_exports else "info",
                metadata={"missing_exports": missing_exports},
            )
        )

        pending_candidates = self._pending_second_brain_candidates(run_id)
        checks.append(
            check(
                "second_brain_candidates_processed",
                "passed" if not pending_candidates else "warning",
                "No pending Second Brain candidates." if not pending_candidates else "Some Second Brain candidates are still pending.",
                severity="medium" if pending_candidates else "info",
                metadata={"pending_candidates": pending_candidates},
            )
        )

        warnings = self._warnings(
            artifact_gaps=artifact_gaps,
            pending_candidates=pending_candidates,
            final_report_present=any(item.artifact_key == FINAL_REPORT_ARTIFACT_KEY and item.present for item in artifact_items),
        )
        readiness_status = self._readiness_status(
            run=run,
            final_report_present=any(item.artifact_key == FINAL_REPORT_ARTIFACT_KEY and item.present for item in artifact_items),
            required_goals_total=len(required_goals),
            required_goals_validated=required_validated,
            missing_validation_criteria=missing_validation_criteria,
            missing_artifacts=missing_artifacts,
            artifact_gaps=artifact_gaps,
            missing_metrics=missing_metrics,
            missing_exports=missing_exports,
            pending_candidates=pending_candidates,
            blockers=blockers,
            recommended_reviews=recommended_reviews,
            recommended_arbitrations=recommended_arbitrations,
        )
        can_finalize = readiness_status in {"ready", "ready_with_gaps"}
        payload = {
            "schema_name": "validation_readiness",
            "schema_version": "phase10.v1",
            "run_id": run_id,
            "required_goals_total": len(required_goals),
            "required_goals_validated": required_validated,
            "required_goals_blocked": required_blocked,
            "missing_validation_criteria": missing_validation_criteria,
            "missing_artifacts": missing_artifacts,
            "artifact_gaps": artifact_gaps,
            "missing_metrics": missing_metrics,
            "missing_exports": missing_exports,
            "second_brain_pending_candidates": pending_candidates,
            "recommended_reviews": recommended_reviews,
            "recommended_arbitrations": recommended_arbitrations,
            "blockers": blockers,
            "warnings": warnings,
            "readiness_status": readiness_status,
            "can_finalize": can_finalize,
            "goals": [item.model_dump(mode="json") for item in goal_items],
            "artifacts": [item.model_dump(mode="json") for item in artifact_items],
            "source_refs": [ref.model_dump(mode="json") for ref in source_refs],
        }
        source_hash = readiness_source_hash(payload)
        return ValidationReadiness(
            **payload,
            generated_at=now_utc(),
            checks=checks,
            source_hash=source_hash,
        )

    def checks_for_run(self, run_id: str) -> dict[str, Any]:
        readiness = self.evaluate_run(run_id)
        return {
            "schema_name": "validation_checks",
            "schema_version": readiness.schema_version,
            "run_id": run_id,
            "generated_at": readiness.generated_at.isoformat(),
            "readiness_status": readiness.readiness_status,
            "can_finalize": readiness.can_finalize,
            "checks": [item.model_dump(mode="json") for item in readiness.checks],
        }

    def _artifact_readiness(self, artifacts: list[Artifact]) -> tuple[list[ArtifactReadinessItem], list[str], list[dict[str, Any]]]:
        by_key = {artifact.artifact_key: artifact for artifact in artifacts}
        required_keys = list(CORE_INPUT_ARTIFACT_KEYS)
        all_keys = [*required_keys]
        if FINAL_REPORT_ARTIFACT_KEY in by_key:
            all_keys.append(FINAL_REPORT_ARTIFACT_KEY)

        items: list[ArtifactReadinessItem] = []
        missing: list[str] = []
        gaps: list[dict[str, Any]] = []
        for artifact_key in all_keys:
            artifact = by_key.get(artifact_key)
            required = artifact_key in required_keys
            if artifact is None or artifact.current_version is None:
                if required:
                    missing.append(f"{artifact_key}.md")
                items.append(
                    ArtifactReadinessItem(
                        artifact_key=artifact_key,
                        required=required,
                        present=False,
                    )
                )
                continue
            version = artifact.current_version
            readiness_payload = version.readiness_payload if isinstance(version.readiness_payload, dict) else {}
            gap_payload = version.gap_payload if isinstance(version.gap_payload, dict) else {}
            labels = artifact_gap_labels(readiness_payload, gap_payload, artifact.metadata_payload)
            status = enum_value(artifact.status)
            readiness_status = str(readiness_payload.get("readiness_status") or artifact.metadata_payload.get("readiness_status") or "").strip()
            if required and (labels or status in {"blocked", "failed"}):
                gaps.append(
                    {
                        "artifact_key": artifact_key,
                        "artifact_id": artifact.id,
                        "status": status,
                        "gaps": labels or [f"artifact_status_{status}"],
                    }
                )
            items.append(
                ArtifactReadinessItem(
                    artifact_key=artifact_key,
                    required=required,
                    present=True,
                    status=status,
                    artifact_id=artifact.id,
                    current_version_id=artifact.current_version_id,
                    readiness_status=readiness_status or None,
                    gaps=labels,
                )
            )
        return items, missing, gaps

    def _missing_exports(self, run_id: str) -> list[str]:
        service = RunExportService(self.session)
        checks = {
            "metrics_report.json": lambda: service.metrics_report(run_id),
            "timeline_export.json": lambda: service.timeline_export(run_id),
            "decision_log.json": lambda: service.decision_log(run_id),
            "second_brain_candidates.json": lambda: service.second_brain_candidates(run_id),
            "artifact_bundle_manifest.json": lambda: service.artifact_bundle_manifest(run_id),
            "artifact_bundle.json": lambda: service.artifact_bundle(run_id),
            "metrics.csv": lambda: service.metrics_csv(run_id),
            "run.json": lambda: service.run_json(run_id),
        }
        missing: list[str] = []
        for export_name in CORE_EXPORTS:
            try:
                payload = checks[export_name]()
            except Exception:
                missing.append(export_name)
                continue
            if export_name.endswith(".csv"):
                if not isinstance(payload, str) or not payload.strip().startswith("section,key,value"):
                    missing.append(export_name)
                continue
            if not isinstance(payload, dict) or not payload.get("schema_name"):
                missing.append(export_name)
        return missing

    def _pending_second_brain_candidates(self, run_id: str) -> list[dict[str, Any]]:
        atoms = self.session.scalars(
            select(KnowledgeAtom)
            .where(KnowledgeAtom.run_id == run_id, KnowledgeAtom.status == KnowledgeAtomStatus.CANDIDATE)
            .order_by(KnowledgeAtom.created_at.asc())
            .limit(50)
        ).all()
        return [
            {
                "knowledge_atom_id": atom.id,
                "title": atom.title,
                "source_type": atom.source_type,
                "source_id": atom.source_id,
            }
            for atom in atoms
        ]

    def _warnings(
        self,
        *,
        artifact_gaps: list[dict[str, Any]],
        pending_candidates: list[dict[str, Any]],
        final_report_present: bool,
    ) -> list[str]:
        warnings: list[str] = []
        if artifact_gaps:
            warnings.append("artifact_gaps_present")
        if pending_candidates:
            warnings.append("second_brain_candidates_pending")
        if not final_report_present:
            warnings.append("final_report_not_yet_generated")
        return warnings

    def _readiness_status(
        self,
        *,
        run: Run,
        final_report_present: bool,
        required_goals_total: int,
        required_goals_validated: int,
        missing_validation_criteria: list[dict[str, Any]],
        missing_artifacts: list[str],
        artifact_gaps: list[dict[str, Any]],
        missing_metrics: list[str],
        missing_exports: list[str],
        pending_candidates: list[dict[str, Any]],
        blockers: list[dict[str, Any]],
        recommended_reviews: list[dict[str, Any]],
        recommended_arbitrations: list[dict[str, Any]],
    ) -> str:
        if enum_value(run.status) == "failed":
            return "failed"
        if final_report_present and enum_value(run.status) == "completed" and str(run.stop_reason or "") in {"finalized", "completed"}:
            return "finalized"
        if blockers:
            return "blocked"
        if recommended_arbitrations:
            return "needs_arbitration"
        if recommended_reviews:
            return "needs_review"
        if (
            required_goals_total == 0
            or required_goals_validated < required_goals_total
            or missing_validation_criteria
            or missing_artifacts
            or missing_metrics
            or missing_exports
            or pending_candidates
        ):
            return "not_ready"
        if artifact_gaps:
            return "ready_with_gaps"
        return "ready"

    def _source_refs(
        self,
        *,
        run: Run,
        goals: list[Goal],
        artifacts: list[Artifact],
        snapshot: MetricsSnapshot | None,
        events: list[Event],
    ) -> list[ValidationSourceRef]:
        refs: list[ValidationSourceRef] = [
            ValidationSourceRef(source_type="run", source_id=run.id, label=run.title, status=enum_value(run.status)),
        ]
        refs.extend(
            ValidationSourceRef(
                source_type="goal",
                source_id=goal.id,
                label=goal.title,
                status=enum_value(goal.status),
            )
            for goal in goals[:24]
        )
        refs.extend(
            ValidationSourceRef(
                source_type="artifact",
                source_id=artifact.id,
                label=artifact.artifact_key,
                status=enum_value(artifact.status),
                content_hash=artifact.current_version.content_hash if artifact.current_version else None,
            )
            for artifact in artifacts[:24]
        )
        if snapshot is not None:
            refs.append(
                ValidationSourceRef(
                    source_type="metrics_snapshot",
                    source_id=snapshot.id,
                    label=snapshot.scope_type,
                    status="current" if snapshot.is_current else "historical",
                    content_hash=snapshot.source_hash,
                )
            )
        refs.extend(
            ValidationSourceRef(
                source_type="event",
                source_id=event.id,
                label=enum_value(event.event_type),
            )
            for event in events[:8]
        )
        return refs[:80]
