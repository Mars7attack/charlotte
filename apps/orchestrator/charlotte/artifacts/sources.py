from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from charlotte.artifacts.contracts import ArtifactSourceRef, ArtifactTypeSpec
from charlotte.artifacts.gap_analysis import summarize_missing_sources
from charlotte.artifacts.idempotency import build_source_hash, stable_hash
from charlotte.persistence.models import (
    AgentSession,
    Artifact,
    ArtifactVersion,
    Decision,
    Discussion,
    Goal,
    RoleSnapshot,
    Run,
    WorkSession,
    WorkSessionStatus,
)


@dataclass(slots=True)
class ArtifactSourceBundle:
    run: Run
    goal: Goal
    spec: ArtifactTypeSpec
    product_work_session: WorkSession | None
    cto_work_session: WorkSession | None
    marketing_work_session: WorkSession | None
    current_artifacts: list[Artifact]
    current_artifact_versions: list[ArtifactVersion]
    decisions: list[Decision]
    role_snapshots: list[RoleSnapshot]
    review_reports: list[AgentSession]
    discussions: list[Discussion]
    work_sessions_by_domain: dict[str, list[WorkSession]]
    source_refs: list[ArtifactSourceRef]
    source_hash: str
    source_gaps: list[str]
    source_coverage: list[str]

    def source_ref_payloads(self) -> list[dict[str, Any]]:
        return [ref.model_dump(mode="json") for ref in self.source_refs]

    @property
    def artifacts_by_key(self) -> dict[str, Artifact]:
        return {artifact.artifact_key: artifact for artifact in self.current_artifacts}


class ArtifactSourceResolver:
    def __init__(self, session: Session) -> None:
        self.session = session

    def resolve(self, *, run: Run, goal: Goal, spec: ArtifactTypeSpec) -> ArtifactSourceBundle:
        work_sessions = list(
            self.session.scalars(
                select(WorkSession)
                .where(
                    WorkSession.run_id == run.id,
                    WorkSession.status == WorkSessionStatus.COMPLETED,
                )
                .order_by(WorkSession.created_at.asc())
            ).all()
        )
        work_sessions_by_domain = self._group_work_sessions_by_domain(work_sessions)
        product_work_session = self._latest_completed_work_session(work_sessions_by_domain, "product")
        cto_work_session = self._latest_completed_work_session(work_sessions_by_domain, "cto")
        marketing_work_session = self._latest_completed_work_session(work_sessions_by_domain, "marketing")

        current_artifacts = list(
            self.session.scalars(
                select(Artifact)
                .where(Artifact.run_id == run.id)
                .options(selectinload(Artifact.current_version))
                .order_by(Artifact.created_at.asc())
            ).all()
        )
        current_versions = [artifact.current_version for artifact in current_artifacts if artifact.current_version is not None]
        decisions = list(
            self.session.scalars(select(Decision).where(Decision.run_id == run.id).order_by(Decision.created_at.asc())).all()
        )
        role_snapshots = list(
            self.session.scalars(select(RoleSnapshot).where(RoleSnapshot.run_id == run.id).order_by(RoleSnapshot.created_at.asc())).all()
        )
        review_reports = list(
            self.session.scalars(
                select(AgentSession)
                .where(AgentSession.run_id == run.id, AgentSession.output_contract == "review_report")
                .order_by(AgentSession.created_at.asc())
            ).all()
        )
        discussions = list(
            self.session.scalars(
                select(Discussion)
                .where(Discussion.run_id == run.id)
                .order_by(Discussion.created_at.asc())
            ).all()
        )

        required_labels, source_refs = self._source_refs_for_spec(
            spec=spec,
            goal=goal,
            product_work_session=product_work_session,
            cto_work_session=cto_work_session,
            marketing_work_session=marketing_work_session,
            current_artifacts=current_artifacts,
            decisions=decisions,
            role_snapshots=role_snapshots,
            review_reports=review_reports,
            discussions=discussions,
        )
        source_coverage = self._coverage_labels(source_refs)
        source_gaps = summarize_missing_sources(required_labels=required_labels, available_labels=source_coverage)
        source_hash = build_source_hash([ref.model_dump(mode="json") for ref in source_refs])

        return ArtifactSourceBundle(
            run=run,
            goal=goal,
            spec=spec,
            product_work_session=product_work_session,
            cto_work_session=cto_work_session,
            marketing_work_session=marketing_work_session,
            current_artifacts=current_artifacts,
            current_artifact_versions=current_versions,
            decisions=decisions,
            role_snapshots=role_snapshots,
            review_reports=[session for session in review_reports if session.output_payload],
            discussions=discussions,
            work_sessions_by_domain=work_sessions_by_domain,
            source_refs=source_refs,
            source_hash=source_hash,
            source_gaps=source_gaps,
            source_coverage=source_coverage,
        )

    def _source_refs_for_spec(
        self,
        *,
        spec: ArtifactTypeSpec,
        goal: Goal,
        product_work_session: WorkSession | None,
        cto_work_session: WorkSession | None,
        marketing_work_session: WorkSession | None,
        current_artifacts: list[Artifact],
        decisions: list[Decision],
        role_snapshots: list[RoleSnapshot],
        review_reports: list[AgentSession],
        discussions: list[Discussion],
    ) -> tuple[list[str], list[ArtifactSourceRef]]:
        refs: list[ArtifactSourceRef] = [self._goal_source_ref(goal)]
        required_labels: list[str] = []

        artifact_map = {artifact.artifact_key: artifact for artifact in current_artifacts}

        if product_work_session is not None:
            refs.append(self._work_session_source_ref(product_work_session, label="Product Supervisor Rollup"))
        if cto_work_session is not None:
            refs.append(self._work_session_source_ref(cto_work_session, label="CTO Supervisor Rollup"))
        if marketing_work_session is not None:
            refs.append(self._work_session_source_ref(marketing_work_session, label="Marketing Supervisor Rollup"))

        if spec.artifact_family == "phase04":
            required_labels.extend(["goal"])
            if spec.artifact_key != "05_decision_log":
                required_labels.extend(["domain:product", "domain:cto"])
        elif spec.artifact_key == "02_prd":
            required_labels.extend(["domain:product", "domain:cto"])
            self._append_artifact_ref(refs, artifact_map.get("01_project_brief"))
            self._append_artifact_ref(refs, artifact_map.get("02_product_scope_mvp"))
        elif spec.artifact_key == "03_tech_spec":
            required_labels.extend(["domain:cto", "domain:product"])
            self._append_artifact_ref(refs, artifact_map.get("03_technical_architecture_brief"))
            self._append_artifact_ref(refs, artifact_map.get("04_test_strategy_draft"))
        elif spec.artifact_key == "04_marketing_plan":
            required_labels.extend(["domain:marketing", "domain:product"])
            self._append_artifact_ref(refs, artifact_map.get("02_product_scope_mvp"))
            self._append_artifact_ref(refs, artifact_map.get("02_prd"))
        elif spec.artifact_key == "05_backlog":
            required_labels.extend(["artifact:02_prd", "domain:product"])
            self._append_artifact_ref(refs, artifact_map.get("02_prd"))
            self._append_artifact_ref(refs, artifact_map.get("03_tech_spec"))
            self._append_artifact_ref(refs, artifact_map.get("02_product_scope_mvp"))
        elif spec.artifact_key == "06_risk_review":
            required_labels.extend(["review_report", "decision"])
            self._append_artifact_ref(refs, artifact_map.get("02_prd"))
            self._append_artifact_ref(refs, artifact_map.get("03_tech_spec"))
            self._append_artifact_ref(refs, artifact_map.get("04_marketing_plan"))
            self._append_artifact_ref(refs, artifact_map.get("05_backlog"))
        elif spec.artifact_key == "final_report_readiness":
            required_labels.extend(["artifact", "decision"])
            for key in ("02_prd", "03_tech_spec", "04_marketing_plan", "05_backlog", "06_risk_review"):
                self._append_artifact_ref(refs, artifact_map.get(key))

        if decisions:
            refs.extend(self._decision_source_ref(decision) for decision in decisions)
            required_labels.append("decision")
        if role_snapshots:
            refs.extend(self._role_snapshot_source_ref(snapshot) for snapshot in role_snapshots[-5:])
        if review_reports:
            refs.extend(self._agent_session_source_ref(session) for session in review_reports if session.output_payload)
        if discussions:
            refs.extend(self._discussion_source_ref(discussion) for discussion in discussions if discussion.summary)

        return required_labels, self._dedupe_refs(refs)

    def _coverage_labels(self, refs: list[ArtifactSourceRef]) -> list[str]:
        labels = ["goal"]
        for ref in refs:
            labels.append(ref.source_type)
            if ref.source_type == "work_session" and ref.label:
                lower_label = ref.label.lower()
                if "product" in lower_label:
                    labels.append("domain:product")
                if "cto" in lower_label:
                    labels.append("domain:cto")
                if "marketing" in lower_label:
                    labels.append("domain:marketing")
            if ref.source_type == "artifact" and ref.label:
                labels.append(f"artifact:{ref.label}")
            if ref.output_contract == "review_report":
                labels.append("review_report")
            if ref.source_type == "decision":
                labels.append("decision")
        deduped: list[str] = []
        seen: set[str] = set()
        for label in labels:
            normalized = str(label).strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            deduped.append(normalized)
        return deduped

    def _group_work_sessions_by_domain(self, work_sessions: list[WorkSession]) -> dict[str, list[WorkSession]]:
        grouped: dict[str, list[WorkSession]] = {}
        for work_session in work_sessions:
            if not work_session.domain:
                continue
            grouped.setdefault(work_session.domain, []).append(work_session)
        return grouped

    def _latest_completed_work_session(
        self,
        grouped: dict[str, list[WorkSession]],
        domain: str,
    ) -> WorkSession | None:
        items = grouped.get(domain, [])
        return items[-1] if items else None

    def _append_artifact_ref(self, refs: list[ArtifactSourceRef], artifact: Artifact | None) -> None:
        if artifact is None or artifact.current_version is None:
            return
        refs.append(self._artifact_version_source_ref(artifact.current_version, artifact_key=artifact.artifact_key))

    def _work_session_source_ref(self, work_session: WorkSession, *, label: str) -> ArtifactSourceRef:
        payload = work_session.rollup_report or {}
        return ArtifactSourceRef(
            source_type="work_session",
            source_id=work_session.id,
            output_contract=str(payload.get("schema_name") or "supervisor_rollup_report"),
            validation_status="valid" if payload else "invalid",
            content_hash=stable_hash(payload),
            label=label,
            summary=str(payload.get("synthesis") or work_session.summary or "")[:600] or None,
        )

    def _decision_source_ref(self, decision: Decision) -> ArtifactSourceRef:
        payload = dict(decision.payload or {})
        payload.pop("impacted_artifacts", None)
        payload.pop("impacted_goals", None)
        return ArtifactSourceRef(
            source_type="decision",
            source_id=decision.id,
            output_contract="decision_packet",
            validation_status=decision.status.value,
            content_hash=stable_hash(
                {
                    "title": decision.title,
                    "status": decision.status.value,
                    "decision_type": decision.decision_type.value,
                    "payload": payload,
                    "rationale": decision.rationale,
                    "supersedes_decision_id": decision.supersedes_decision_id,
                }
            ),
            label=decision.title,
            summary=decision.description[:600],
        )

    def _role_snapshot_source_ref(self, snapshot: RoleSnapshot) -> ArtifactSourceRef:
        return ArtifactSourceRef(
            source_type="role_snapshot",
            source_id=snapshot.id,
            output_contract=None,
            validation_status="valid",
            content_hash=stable_hash(snapshot.content),
            label=f"Role snapshot {snapshot.role.value}",
            summary=str(snapshot.content.get("direction") or snapshot.content.get("control_loop_reason") or "")[:600] or None,
        )

    def _agent_session_source_ref(self, session: AgentSession) -> ArtifactSourceRef:
        payload = session.output_payload or {}
        validation_status = session.validation_status.value if session.validation_status is not None else None
        return ArtifactSourceRef(
            source_type="agent_session",
            source_id=session.id,
            output_contract=str(session.output_contract or "review_report"),
            validation_status=validation_status,
            content_hash=stable_hash(payload),
            label=str(session.review_kind or session.output_contract or "agent_session"),
            summary=str(payload.get("final_recommendation") or payload.get("rationale") or "")[:600] or None,
        )

    def _discussion_source_ref(self, discussion: Discussion) -> ArtifactSourceRef:
        payload = {
            "summary": discussion.summary,
            "decision_output": discussion.decision_output,
            "participants": discussion.participants,
            "objective": discussion.objective,
        }
        return ArtifactSourceRef(
            source_type="discussion",
            source_id=discussion.id,
            output_contract="discussion_summary",
            validation_status=str(discussion.status or "completed"),
            content_hash=stable_hash(payload),
            label=discussion.title,
            summary=str((discussion.summary or {}).get("objective") or discussion.objective or "")[:600] or None,
        )

    def _artifact_version_source_ref(self, version: ArtifactVersion, *, artifact_key: str) -> ArtifactSourceRef:
        return ArtifactSourceRef(
            source_type="artifact",
            source_id=version.id,
            output_contract="artifact_version",
            validation_status=version.validation_status.value if version.validation_status else None,
            content_hash=version.content_hash,
            label=artifact_key,
            summary=version.summary[:600],
        )

    def _goal_source_ref(self, goal: Goal) -> ArtifactSourceRef:
        return ArtifactSourceRef(
            source_type="goal",
            source_id=goal.id,
            output_contract=None,
            validation_status=goal.status.value,
            content_hash=stable_hash(
                {
                    "goal_id": goal.id,
                    "title": goal.title,
                    "description": goal.description,
                    "validation_criteria": goal.validation_criteria,
                    "blockers": goal.blockers,
                }
            ),
            label=f"Goal {goal.title}",
            summary=goal.description[:300],
        )

    def _dedupe_refs(self, refs: list[ArtifactSourceRef]) -> list[ArtifactSourceRef]:
        deduped: list[ArtifactSourceRef] = []
        seen: set[tuple[str, str, str]] = set()
        for ref in refs:
            key = (ref.source_type, ref.source_id, ref.content_hash)
            if key in seen:
                continue
            seen.add(key)
            deduped.append(ref)
        return deduped
