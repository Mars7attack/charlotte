from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from charlotte.artifacts.contracts import ArtifactSourceRef
from charlotte.review.contracts import ArtifactRevisionRequest


def _clean_non_empty_strings(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value and value.strip()]


class DecisionUpdateInstruction(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    action: Literal["create", "validate", "reject", "supersede"]
    decision_id: str | None = None
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(min_length=8, max_length=2000)
    decision_type: Literal[
        "product",
        "technical",
        "marketing",
        "architecture",
        "workflow",
        "sandbox",
        "context",
        "second_brain",
    ]
    rationale: str = Field(min_length=8, max_length=3000)
    alternatives_considered: list[str] = Field(default_factory=list, max_length=8)
    risks: list[str] = Field(default_factory=list, max_length=10)
    impacted_artifacts: list[str] = Field(default_factory=list, max_length=10)
    impacted_goals: list[str] = Field(default_factory=list, max_length=10)
    supersedes_decision_id: str | None = None

    @field_validator("alternatives_considered", "risks", "impacted_artifacts", "impacted_goals")
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class GoalUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    goal_id: str
    status: Literal[
        "not_started",
        "in_progress",
        "blocked",
        "needs_input",
        "needs_review",
        "needs_arbitration",
        "validated",
        "rejected",
        "superseded",
        "cancelled",
    ]
    reason: str = Field(min_length=8, max_length=800)


class ArbitrationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["arbitration_result"] = "arbitration_result"
    schema_version: str = "phase05.v1"
    contract_version: str = "1.0"
    decision_question: str = Field(min_length=8, max_length=1200)
    context_sources: list[ArtifactSourceRef] = Field(default_factory=list, max_length=24)
    selected_option: str = Field(min_length=3, max_length=600)
    rationale: str = Field(min_length=8, max_length=3000)
    alternatives_considered: list[str] = Field(default_factory=list, max_length=8)
    risks: list[str] = Field(default_factory=list, max_length=10)
    decision_updates: list[DecisionUpdateInstruction] = Field(default_factory=list, max_length=8)
    goal_updates_requested: list[GoalUpdateRequest] = Field(default_factory=list, max_length=8)
    artifact_revision_requests: list[ArtifactRevisionRequest] = Field(default_factory=list, max_length=8)
    requires_user_input: bool = False

    @field_validator("alternatives_considered", "risks")
    @classmethod
    def normalize_result_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)
