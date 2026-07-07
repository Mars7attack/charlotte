from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from charlotte.second_brain.contracts import SourceRef


def _clean_strings(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value and value.strip()]


class StateDigestPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["state_digest"] = "state_digest"
    schema_version: str = "phase07.v1"
    contract_version: str = "phase07.v1"
    run_id: str = Field(min_length=8, max_length=80)
    current_goal: dict[str, Any] | None = None
    current_phase: str | None = Field(default=None, max_length=120)
    key_decisions: list[dict[str, Any]] = Field(default_factory=list, max_length=16)
    active_blockers: list[dict[str, Any]] = Field(default_factory=list, max_length=16)
    open_questions: list[str] = Field(default_factory=list, max_length=16)
    current_artifacts: list[dict[str, Any]] = Field(default_factory=list, max_length=16)
    current_discussions: list[dict[str, Any]] = Field(default_factory=list, max_length=16)
    current_reviews: list[dict[str, Any]] = Field(default_factory=list, max_length=16)
    second_brain_signals: list[dict[str, Any]] = Field(default_factory=list, max_length=16)
    next_expected_actions: list[str] = Field(default_factory=list, max_length=16)
    deprecated_context: list[str] = Field(default_factory=list, max_length=16)
    source_refs: list[SourceRef] = Field(default_factory=list, max_length=32)

    @field_validator("open_questions", "next_expected_actions", "deprecated_context")
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return _clean_strings(value)


class WorkSessionSummaryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["work_session_summary"] = "work_session_summary"
    schema_version: str = "phase07.v1"
    contract_version: str = "phase07.v1"
    work_session_id: str = Field(min_length=8, max_length=80)
    domain: str | None = Field(default=None, max_length=80)
    session_type: str | None = Field(default=None, max_length=120)
    summary: str = Field(min_length=8, max_length=3000)
    blockers: list[str] = Field(default_factory=list, max_length=12)
    decisions_referenced: list[str] = Field(default_factory=list, max_length=16)
    source_refs: list[SourceRef] = Field(default_factory=list, max_length=24)

    @field_validator("blockers", "decisions_referenced")
    @classmethod
    def normalize_work_lists(cls, value: list[str]) -> list[str]:
        return _clean_strings(value)


class ArtifactSummaryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["artifact_summary"] = "artifact_summary"
    schema_version: str = "phase07.v1"
    contract_version: str = "phase07.v1"
    artifact_id: str = Field(min_length=8, max_length=80)
    artifact_version_id: str = Field(min_length=8, max_length=80)
    artifact_key: str = Field(min_length=3, max_length=120)
    status: str = Field(min_length=3, max_length=80)
    readiness: str = Field(min_length=2, max_length=240)
    gaps: list[str] = Field(default_factory=list, max_length=12)
    decisions_referenced: list[str] = Field(default_factory=list, max_length=16)
    source_refs: list[SourceRef] = Field(default_factory=list, max_length=24)

    @field_validator("gaps", "decisions_referenced")
    @classmethod
    def normalize_artifact_lists(cls, value: list[str]) -> list[str]:
        return _clean_strings(value)


class ContextCompressionReport(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["context_compression_report"] = "context_compression_report"
    schema_version: str = "phase07.v1"
    contract_version: str = "phase07.v1"
    run_id: str = Field(min_length=8, max_length=80)
    mode: str = Field(min_length=3, max_length=80)
    status: str = Field(min_length=3, max_length=80)
    reused: bool = False
    source_hash: str = Field(min_length=12, max_length=128)
    state_digest_id: str | None = Field(default=None, max_length=80)
    role_snapshot_ids: list[str] = Field(default_factory=list, max_length=12)
    summary_refs: list[str] = Field(default_factory=list, max_length=24)
    warnings: list[str] = Field(default_factory=list, max_length=16)
    source_refs: list[SourceRef] = Field(default_factory=list, max_length=32)

    @field_validator("role_snapshot_ids", "summary_refs", "warnings")
    @classmethod
    def normalize_report_lists(cls, value: list[str]) -> list[str]:
        return _clean_strings(value)
