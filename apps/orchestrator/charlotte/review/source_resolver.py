from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import ArtifactSourceRef
from charlotte.artifacts.idempotency import build_source_hash, stable_hash
from charlotte.persistence.models import AgentSession, Artifact, ArtifactVersion, Decision, Goal, Run


@dataclass(slots=True)
class ReviewSourceBundle:
    run: Run
    goal: Goal
    review_kind: str
    reviewed_artifact: Artifact | None
    reviewed_version: ArtifactVersion | None
    current_artifacts: list[Artifact]
    decisions: list[Decision]
    prior_reviews: list[AgentSession]
    source_refs: list[ArtifactSourceRef]
    source_hash: str

    def source_ref_payloads(self) -> list[dict[str, Any]]:
        return [ref.model_dump(mode="json") for ref in self.source_refs]


class ReviewSourceResolver:
    def __init__(self, session: Session) -> None:
        self.session = session

    def resolve(
        self,
        *,
        run: Run,
        goal: Goal,
        review_kind: str,
        artifact: Artifact | None = None,
        version: ArtifactVersion | None = None,
    ) -> ReviewSourceBundle:
        current_artifacts = list(
            self.session.scalars(select(Artifact).where(Artifact.run_id == run.id).order_by(Artifact.created_at.asc())).all()
        )
        decisions = list(
            self.session.scalars(select(Decision).where(Decision.run_id == run.id).order_by(Decision.created_at.asc())).all()
        )
        prior_reviews = list(
            self.session.scalars(
                select(AgentSession)
                .where(AgentSession.run_id == run.id, AgentSession.output_contract == "review_report")
                .order_by(AgentSession.created_at.asc())
            ).all()
        )

        source_refs: list[ArtifactSourceRef] = [
            self._goal_source_ref(goal),
            *[self._artifact_source_ref(item) for item in current_artifacts],
            *[self._decision_source_ref(item) for item in decisions],
            *[self._review_source_ref(item) for item in prior_reviews if item.output_payload],
        ]
        if artifact is not None:
            source_refs.append(self._artifact_source_ref(artifact))
        if version is not None:
            source_refs.append(self._artifact_version_source_ref(version))

        return ReviewSourceBundle(
            run=run,
            goal=goal,
            review_kind=review_kind,
            reviewed_artifact=artifact,
            reviewed_version=version,
            current_artifacts=current_artifacts,
            decisions=decisions,
            prior_reviews=[item for item in prior_reviews if item.output_payload],
            source_refs=source_refs,
            source_hash=build_source_hash([ref.model_dump(mode="json") for ref in source_refs]),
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
            label=goal.title,
            summary=goal.description[:400],
        )

    def _artifact_source_ref(self, artifact: Artifact) -> ArtifactSourceRef:
        return ArtifactSourceRef(
            source_type="artifact",
            source_id=artifact.id,
            output_contract="artifact",
            validation_status=artifact.status.value,
            content_hash=stable_hash(
                {
                    "artifact_id": artifact.id,
                    "artifact_key": artifact.artifact_key,
                    "artifact_type": artifact.artifact_type.value,
                    "status": artifact.status.value,
                    "current_version_id": artifact.current_version_id,
                    "metadata": artifact.metadata_payload,
                }
            ),
            label=artifact.artifact_key,
            summary=f"{artifact.name} ({artifact.status.value})",
        )

    def _artifact_version_source_ref(self, version: ArtifactVersion) -> ArtifactSourceRef:
        return ArtifactSourceRef(
            source_type="artifact",
            source_id=version.id,
            output_contract="artifact_version",
            validation_status=version.validation_status.value if version.validation_status else None,
            content_hash=version.content_hash,
            label=version.title,
            summary=version.summary[:400],
        )

    def _decision_source_ref(self, decision: Decision) -> ArtifactSourceRef:
        return ArtifactSourceRef(
            source_type="decision",
            source_id=decision.id,
            output_contract="decision_packet",
            validation_status=decision.status.value,
            content_hash=stable_hash(
                {
                    "decision_id": decision.id,
                    "title": decision.title,
                    "status": decision.status.value,
                    "decision_type": decision.decision_type.value,
                    "rationale": decision.rationale,
                    "payload": decision.payload,
                }
            ),
            label=decision.title,
            summary=decision.description[:400],
        )

    def _review_source_ref(self, session: AgentSession) -> ArtifactSourceRef:
        payload = session.output_payload or {}
        return ArtifactSourceRef(
            source_type="agent_session",
            source_id=session.id,
            output_contract="review_report",
            validation_status=session.validation_status.value if session.validation_status else None,
            content_hash=stable_hash(payload),
            label="Review report",
            summary=str(payload.get("final_recommendation") or payload.get("rationale") or "")[:400] or None,
        )
