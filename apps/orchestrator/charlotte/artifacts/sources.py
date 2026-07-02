from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import ArtifactSourceRef, ArtifactTypeSpec
from charlotte.artifacts.idempotency import build_source_hash, stable_hash
from charlotte.persistence.models import AgentSession, Decision, Goal, RoleSnapshot, Run, WorkSession, WorkSessionStatus


@dataclass(slots=True)
class ArtifactSourceBundle:
    run: Run
    goal: Goal
    spec: ArtifactTypeSpec
    product_work_session: WorkSession
    cto_work_session: WorkSession
    decisions: list[Decision]
    role_snapshots: list[RoleSnapshot]
    review_reports: list[AgentSession]
    source_refs: list[ArtifactSourceRef]
    source_hash: str

    def source_ref_payloads(self) -> list[dict[str, Any]]:
        return [ref.model_dump(mode="json") for ref in self.source_refs]


class ArtifactSourceResolver:
    def __init__(self, session: Session) -> None:
        self.session = session

    def resolve(self, *, run: Run, goal: Goal, spec: ArtifactTypeSpec) -> ArtifactSourceBundle:
        product_work_session = self._latest_completed_work_session(run.id, "product")
        cto_work_session = self._latest_completed_work_session(run.id, "cto")
        if product_work_session is None or cto_work_session is None:
            raise RuntimeError("Artifact generation requires completed product and CTO work sessions.")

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

        source_refs = [
            self._work_session_source_ref(product_work_session, label="Product Supervisor Rollup"),
            self._work_session_source_ref(cto_work_session, label="CTO Supervisor Rollup"),
            *[self._decision_source_ref(decision) for decision in decisions],
            *[self._role_snapshot_source_ref(snapshot) for snapshot in role_snapshots],
            *[self._agent_session_source_ref(session) for session in review_reports if session.output_payload],
            ArtifactSourceRef(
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
            ),
        ]
        source_hash = build_source_hash([ref.model_dump(mode="json") for ref in source_refs])
        return ArtifactSourceBundle(
            run=run,
            goal=goal,
            spec=spec,
            product_work_session=product_work_session,
            cto_work_session=cto_work_session,
            decisions=decisions,
            role_snapshots=role_snapshots,
            review_reports=[session for session in review_reports if session.output_payload],
            source_refs=source_refs,
            source_hash=source_hash,
        )

    def _latest_completed_work_session(self, run_id: str, domain: str) -> WorkSession | None:
        return self.session.scalar(
            select(WorkSession)
            .where(
                WorkSession.run_id == run_id,
                WorkSession.domain == domain,
                WorkSession.status == WorkSessionStatus.COMPLETED,
            )
            .order_by(WorkSession.created_at.desc(), WorkSession.id.desc())
        )

    def _work_session_source_ref(self, work_session: WorkSession, *, label: str) -> ArtifactSourceRef:
        payload = work_session.rollup_report or {}
        return ArtifactSourceRef(
            source_type="work_session",
            source_id=work_session.id,
            output_contract="supervisor_rollup_report",
            validation_status="valid" if payload else "invalid",
            content_hash=stable_hash(payload),
            label=label,
            summary=str(payload.get("synthesis") or work_session.summary or "")[:600] or None,
        )

    def _decision_source_ref(self, decision: Decision) -> ArtifactSourceRef:
        payload = dict(decision.payload or {})
        payload.pop("impacted_artifacts", None)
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
            summary=str(snapshot.content.get("direction") or "")[:600] or None,
        )

    def _agent_session_source_ref(self, session: AgentSession) -> ArtifactSourceRef:
        payload = session.output_payload or {}
        validation_status = session.validation_status.value if session.validation_status is not None else None
        return ArtifactSourceRef(
            source_type="agent_session",
            source_id=session.id,
            output_contract="review_report",
            validation_status=validation_status,
            content_hash=stable_hash(payload),
            label="Review Supervisor Report",
            summary=str(payload.get("final_recommendation") or payload.get("rationale") or "")[:600] or None,
        )
