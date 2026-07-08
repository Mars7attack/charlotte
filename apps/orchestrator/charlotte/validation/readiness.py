from __future__ import annotations

from typing import Any

from charlotte.artifacts.idempotency import stable_hash
from charlotte.validation.contracts import ValidationCheck, ValidationReadiness, ValidationSourceRef


CORE_INPUT_ARTIFACT_KEYS = (
    "01_project_brief",
    "02_prd",
    "03_tech_spec",
    "04_marketing_plan",
    "05_backlog",
    "06_risk_review",
)

FINAL_REPORT_ARTIFACT_KEY = "07_final_report"

CORE_EXPORTS = (
    "metrics_report.json",
    "timeline_export.json",
    "decision_log.json",
    "second_brain_candidates.json",
    "artifact_bundle_manifest.json",
    "artifact_bundle.json",
    "metrics.csv",
    "run.json",
)


def readiness_source_hash(payload: dict[str, Any]) -> str:
    stable_payload = {
        key: value
        for key, value in payload.items()
        if key not in {"generated_at", "source_hash", "checks"}
    }
    return stable_hash(stable_payload)


def check(
    code: str,
    status: str,
    message: str,
    *,
    severity: str = "info",
    source_refs: list[ValidationSourceRef] | None = None,
    metadata: dict[str, Any] | None = None,
) -> ValidationCheck:
    return ValidationCheck(
        code=code,
        status=status,  # type: ignore[arg-type]
        severity=severity,  # type: ignore[arg-type]
        message=message,
        source_refs=source_refs or [],
        metadata=metadata or {},
    )


def readiness_payload_for_hash(readiness: ValidationReadiness) -> dict[str, Any]:
    payload = readiness.model_dump(mode="json")
    payload.pop("generated_at", None)
    payload.pop("source_hash", None)
    return payload
