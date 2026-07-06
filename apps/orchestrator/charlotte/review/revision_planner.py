from __future__ import annotations

from typing import Any

from charlotte.artifacts.contracts import ArtifactSourceRef
from charlotte.review.contracts import ArtifactRevisionRequest


class RevisionPlanner:
    def revision_requests_from_review(self, review_report: dict[str, Any]) -> list[dict[str, Any]]:
        raw_requests = review_report.get("artifact_revision_requests")
        if isinstance(raw_requests, list) and raw_requests:
            return [ArtifactRevisionRequest.model_validate(item).model_dump(mode="json") for item in raw_requests if isinstance(item, dict)]

        signal = str(review_report.get("overall_signal") or "").strip()
        if signal != "needs_revision":
            return []

        review_kind = str(review_report.get("review_kind") or "").strip()
        if review_kind == "cross_artifact_consistency_review":
            return []

        sources = review_report.get("reviewed_sources")
        if not isinstance(sources, list):
            return []

        artifact_key = None
        source_artifact_version_id = None
        source_refs: list[ArtifactSourceRef] = []
        for source in sources:
            if not isinstance(source, dict):
                continue
            source_type = str(source.get("source_type") or "").strip()
            output_contract = str(source.get("output_contract") or "").strip()
            source_id = str(source.get("source_id") or "").strip()
            if source_type == "artifact" and output_contract == "artifact" and artifact_key is None:
                artifact_key = str(source.get("label") or source_id).strip()
            elif source_type == "artifact" and output_contract == "artifact_version" and source_artifact_version_id is None:
                source_artifact_version_id = source_id
            source_refs.append(ArtifactSourceRef.model_validate(source))

        if artifact_key is None:
            return []

        requested_changes = [
            *[str(item).strip() for item in review_report.get("recommended_iterations", []) if str(item).strip()],
            *[str(item).strip() for item in review_report.get("missing_elements", []) if str(item).strip()],
        ]
        if not requested_changes:
            requested_changes = ["Address the issues surfaced by the latest review report."]

        return [
            ArtifactRevisionRequest(
                target_artifact_key=artifact_key,
                source_artifact_version_id=source_artifact_version_id,
                requested_changes=requested_changes[:12],
                reason=str(review_report.get("final_recommendation") or review_report.get("rationale") or "Review requested a revision.")[:1200],
                severity="high",
                related_decision_ids=[],
                source_refs=source_refs[:16],
            ).model_dump(mode="json")
        ]
