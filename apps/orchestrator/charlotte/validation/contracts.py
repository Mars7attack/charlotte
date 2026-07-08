from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


VALIDATION_CONTRACT_VERSION = "phase10.v1"


class ValidationSourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source_type: str = Field(min_length=2, max_length=80)
    source_id: str = Field(min_length=2, max_length=160)
    label: str | None = Field(default=None, max_length=180)
    status: str | None = Field(default=None, max_length=80)
    content_hash: str | None = Field(default=None, max_length=128)


class ValidationCheck(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    code: str = Field(min_length=3, max_length=120)
    status: Literal["passed", "warning", "failed", "skipped"]
    severity: Literal["info", "low", "medium", "high", "critical"] = "info"
    message: str = Field(min_length=3, max_length=1000)
    source_refs: list[ValidationSourceRef] = Field(default_factory=list, max_length=24)
    metadata: dict[str, Any] = Field(default_factory=dict)


class GoalReadinessItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    goal_id: str
    title: str
    priority: str
    status: str
    has_validation_criteria: bool
    criteria_keys: list[str] = Field(default_factory=list, max_length=32)
    blockers: list[dict[str, Any]] = Field(default_factory=list)
    can_count_as_ready: bool


class ArtifactReadinessItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    artifact_key: str
    required: bool = True
    present: bool
    status: str | None = None
    artifact_id: str | None = None
    current_version_id: str | None = None
    readiness_status: str | None = None
    gaps: list[str] = Field(default_factory=list, max_length=24)


class ValidationReadiness(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["validation_readiness"] = "validation_readiness"
    schema_version: str = VALIDATION_CONTRACT_VERSION
    run_id: str
    generated_at: datetime
    required_goals_total: int = 0
    required_goals_validated: int = 0
    required_goals_blocked: int = 0
    missing_validation_criteria: list[dict[str, Any]] = Field(default_factory=list)
    missing_artifacts: list[str] = Field(default_factory=list)
    artifact_gaps: list[dict[str, Any]] = Field(default_factory=list)
    missing_metrics: list[str] = Field(default_factory=list)
    missing_exports: list[str] = Field(default_factory=list)
    second_brain_pending_candidates: list[dict[str, Any]] = Field(default_factory=list)
    recommended_reviews: list[dict[str, Any]] = Field(default_factory=list)
    recommended_arbitrations: list[dict[str, Any]] = Field(default_factory=list)
    blockers: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    readiness_status: Literal[
        "not_ready",
        "needs_review",
        "needs_arbitration",
        "blocked",
        "ready_with_gaps",
        "ready",
        "finalized",
        "failed",
    ]
    can_finalize: bool
    goals: list[GoalReadinessItem] = Field(default_factory=list)
    artifacts: list[ArtifactReadinessItem] = Field(default_factory=list)
    checks: list[ValidationCheck] = Field(default_factory=list)
    source_refs: list[ValidationSourceRef] = Field(default_factory=list, max_length=80)
    source_hash: str = Field(min_length=8, max_length=128)


class RunFinalizationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["run_finalization_result"] = "run_finalization_result"
    schema_version: str = VALIDATION_CONTRACT_VERSION
    run_id: str
    workflow_action_id: str
    generated_at: datetime
    status: Literal["finalized", "blocked", "failed", "skipped"]
    stop_reason: str
    readiness_status: str
    readiness_source_hash: str
    final_report_artifact_id: str | None = None
    final_report_version_id: str | None = None
    final_summary: str
    export_refs: dict[str, str] = Field(default_factory=dict)
    blockers: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    source_refs: list[ValidationSourceRef] = Field(default_factory=list, max_length=80)
