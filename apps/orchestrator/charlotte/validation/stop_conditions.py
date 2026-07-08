from __future__ import annotations

from charlotte.validation.contracts import ValidationReadiness


SUCCESS_STOP_REASONS = {"completed", "finalized"}

PAUSE_STOP_REASONS = {
    "budget_exhausted",
    "cost_budget_exhausted",
    "time_budget_exhausted",
    "iteration_limit_reached",
    "technical_blocker",
    "user_interrupted",
    "incomplete_required_outputs",
    "missing_required_metrics",
    "missing_required_exports",
    "required_goals_not_validated",
    "final_review_required",
    "arbitration_required",
    "second_brain_candidates_pending",
}


def stop_reason_for_readiness(readiness: ValidationReadiness) -> str:
    if readiness.readiness_status == "finalized":
        return "finalized"
    if readiness.required_goals_validated < readiness.required_goals_total:
        return "required_goals_not_validated"
    if readiness.recommended_arbitrations:
        return "arbitration_required"
    if readiness.recommended_reviews:
        return "final_review_required"
    if readiness.blockers:
        return "technical_blocker"
    if readiness.missing_artifacts:
        return "incomplete_required_outputs"
    if readiness.missing_metrics:
        return "missing_required_metrics"
    if readiness.missing_exports:
        return "missing_required_exports"
    if readiness.second_brain_pending_candidates:
        return "second_brain_candidates_pending"
    return "finalized" if readiness.can_finalize else "incomplete_required_outputs"


def finalization_status_for_stop_reason(stop_reason: str) -> str:
    if stop_reason in SUCCESS_STOP_REASONS:
        return "finalized"
    if stop_reason in PAUSE_STOP_REASONS:
        return "blocked"
    return "failed"
