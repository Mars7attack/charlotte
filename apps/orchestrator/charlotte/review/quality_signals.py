from __future__ import annotations

from typing import Any

from charlotte.review.contracts import ArtifactRevisionRequest, QualitySignal


def primary_signal(report: dict[str, Any]) -> str:
    signal = str(report.get("overall_signal") or "").strip()
    return signal or "minor_issues"


def normalize_quality_signals(report: dict[str, Any]) -> list[dict[str, Any]]:
    raw_signals = report.get("quality_signals")
    if isinstance(raw_signals, list) and raw_signals:
        normalized: list[dict[str, Any]] = []
        for entry in raw_signals:
            if not isinstance(entry, dict):
                continue
            normalized.append(QualitySignal.model_validate(entry).model_dump(mode="json"))
        if normalized:
            return normalized

    signal = primary_signal(report)
    severity = "critical" if signal in {"blocked", "needs_arbitration"} else "high" if signal == "needs_revision" else "medium"
    summary = str(report.get("final_recommendation") or report.get("rationale") or signal).strip()
    return [
        QualitySignal(
            signal=signal,
            severity=severity,
            summary=summary[:600] or f"Review signaled {signal}.",
            source_refs=[],
        ).model_dump(mode="json")
    ]


def normalize_revision_requests(report: dict[str, Any]) -> list[dict[str, Any]]:
    raw_requests = report.get("artifact_revision_requests")
    if isinstance(raw_requests, list) and raw_requests:
        normalized: list[dict[str, Any]] = []
        for entry in raw_requests:
            if not isinstance(entry, dict):
                continue
            normalized.append(ArtifactRevisionRequest.model_validate(entry).model_dump(mode="json"))
        return normalized
    return []
