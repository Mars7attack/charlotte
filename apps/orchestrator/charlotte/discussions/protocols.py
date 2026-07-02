from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from charlotte.artifacts.contracts import ArtifactSourceRef
from charlotte.review.contracts import ArtifactRevisionRequest


def _clean_non_empty_strings(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value and value.strip()]


class DiscussionMessage(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    participant: str = Field(min_length=3, max_length=120)
    stance: str = Field(min_length=3, max_length=120)
    message: str = Field(min_length=8, max_length=1600)
    source_refs: list[ArtifactSourceRef] = Field(default_factory=list, max_length=12)


class DiscussionRoundRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["discussion_round"] = "discussion_round"
    schema_version: str = "phase05.v1"
    contract_version: str = "1.0"
    round_number: int = Field(ge=1, le=4)
    round_type: Literal["position", "objection", "response"]
    objective: str = Field(min_length=8, max_length=800)
    participants: list[str] = Field(default_factory=list, max_length=4)
    messages: list[DiscussionMessage] = Field(default_factory=list, max_length=8)
    agreements: list[str] = Field(default_factory=list, max_length=8)
    disagreements: list[str] = Field(default_factory=list, max_length=8)
    open_questions: list[str] = Field(default_factory=list, max_length=8)
    recommendation: str = Field(min_length=8, max_length=1200)
    arbitration_required: bool = False
    artifact_revision_recommended: bool = False
    source_refs: list[ArtifactSourceRef] = Field(default_factory=list, max_length=16)

    @field_validator("participants", "agreements", "disagreements", "open_questions")
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class DiscussionSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["discussion_summary"] = "discussion_summary"
    schema_version: str = "phase05.v1"
    contract_version: str = "1.0"
    objective: str = Field(min_length=8, max_length=800)
    participants: list[str] = Field(default_factory=list, max_length=4)
    rounds_completed: int = Field(ge=1, le=4)
    positions: dict[str, str] = Field(default_factory=dict)
    agreements: list[str] = Field(default_factory=list, max_length=8)
    disagreements: list[str] = Field(default_factory=list, max_length=8)
    open_questions: list[str] = Field(default_factory=list, max_length=8)
    decisions_recommended: list[str] = Field(default_factory=list, max_length=8)
    arbitration_required: bool = False
    artifact_revision_recommended: bool = False
    artifact_revision_requests: list[ArtifactRevisionRequest] = Field(default_factory=list, max_length=8)
    source_refs: list[ArtifactSourceRef] = Field(default_factory=list, max_length=16)

    @field_validator("participants", "agreements", "disagreements", "open_questions", "decisions_recommended")
    @classmethod
    def normalize_summary_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)
