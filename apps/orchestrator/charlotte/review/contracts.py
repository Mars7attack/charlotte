from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from charlotte.artifacts.contracts import ArtifactSourceRef


REVIEW_SIGNALS = ("ok", "minor_issues", "needs_revision", "needs_arbitration", "blocked")
REVIEW_SCORE_BANDS = ("low", "medium", "high")
REVIEW_SEVERITIES = ("low", "medium", "high", "critical")


def _clean_non_empty_strings(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value and value.strip()]


class QualitySignal(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["quality_signal"] = "quality_signal"
    schema_version: str = "phase05.v1"
    contract_version: str = "1.0"
    signal: Literal["ok", "minor_issues", "needs_revision", "needs_arbitration", "blocked"]
    dimension: str | None = Field(default=None, max_length=120)
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    summary: str = Field(min_length=8, max_length=600)
    score: int | None = Field(default=None, ge=0, le=3)
    score_band: Literal["low", "medium", "high"] | None = None
    source_refs: list[ArtifactSourceRef] = Field(default_factory=list, max_length=12)


class ReviewDimension(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=3, max_length=120)
    signal: Literal["ok", "minor_issues", "needs_revision", "needs_arbitration", "blocked"]
    notes: str = Field(min_length=8, max_length=800)
    score: int | None = Field(default=None, ge=0, le=3)
    score_band: Literal["low", "medium", "high"] | None = None


class ArtifactRevisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["artifact_revision_request"] = "artifact_revision_request"
    schema_version: str = "phase05.v1"
    contract_version: str = "1.0"
    target_artifact_key: str = Field(min_length=3, max_length=120)
    target_artifact_id: str | None = None
    source_artifact_version_id: str | None = None
    requested_changes: list[str] = Field(default_factory=list, max_length=12)
    reason: str = Field(min_length=8, max_length=1200)
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    related_decision_ids: list[str] = Field(default_factory=list, max_length=8)
    source_refs: list[ArtifactSourceRef] = Field(default_factory=list, max_length=16)

    @field_validator("requested_changes", "related_decision_ids")
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class ReviewReport(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["review_report"] = "review_report"
    schema_version: str = "phase05.v1"
    contract_version: str = "2.0"
    review_kind: str = Field(min_length=3, max_length=120)
    reviewed_sources: list[ArtifactSourceRef] = Field(default_factory=list, max_length=24)
    contradictions: list[str] = Field(default_factory=list, max_length=10)
    risks: list[str] = Field(default_factory=list, max_length=12)
    missing_elements: list[str] = Field(default_factory=list, max_length=10)
    quality_signals: list[QualitySignal] = Field(default_factory=list, max_length=12)
    dimensions: list[ReviewDimension] = Field(default_factory=list, max_length=10)
    overall_signal: Literal["ok", "minor_issues", "needs_revision", "needs_arbitration", "blocked"]
    rationale: str = Field(min_length=8, max_length=3000)
    recommended_iterations: list[str] = Field(default_factory=list, max_length=12)
    needs_discussion: bool = False
    needs_arbitration: bool = False
    artifact_revision_requests: list[ArtifactRevisionRequest] = Field(default_factory=list, max_length=8)
    decision_questions: list[str] = Field(default_factory=list, max_length=8)
    final_recommendation: str = Field(min_length=8, max_length=1200)

    @field_validator(
        "contradictions",
        "risks",
        "missing_elements",
        "recommended_iterations",
        "decision_questions",
    )
    @classmethod
    def normalize_review_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)
