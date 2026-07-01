from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from charlotte.contracts.decisions import DecisionPacket


def _clean_non_empty_strings(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value and value.strip()]


class ReportFinding(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=160)
    detail: str = Field(min_length=8, max_length=2000)
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    evidence: list[str] = Field(default_factory=list, max_length=8)

    @field_validator("evidence")
    @classmethod
    def normalize_evidence(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class ArtifactCreated(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=140)
    kind: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=3, max_length=300)


class SecondBrainCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=160)
    summary: str = Field(min_length=8, max_length=600)
    tags: list[str] = Field(default_factory=list, max_length=8)

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class SubagentReport(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["subagent_report"] = "subagent_report"
    schema_version: str = "1.0"
    contract_version: str = "1.0"
    agent: str = Field(min_length=3, max_length=120)
    task: str = Field(min_length=8, max_length=1000)
    summary: str = Field(min_length=12, max_length=3000)
    findings: list[ReportFinding] = Field(default_factory=list, max_length=8)
    recommendations: list[str] = Field(default_factory=list, max_length=8)
    decisions_proposed: list[DecisionPacket] = Field(default_factory=list, max_length=6)
    risks: list[str] = Field(default_factory=list, max_length=10)
    blockers: list[str] = Field(default_factory=list, max_length=6)
    artifacts_created: list[ArtifactCreated] = Field(default_factory=list, max_length=6)
    evidence: list[str] = Field(default_factory=list, max_length=8)
    second_brain_candidates: list[SecondBrainCandidate] = Field(default_factory=list, max_length=6)

    @field_validator("recommendations", "risks", "blockers", "evidence")
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class SupervisorRollupReport(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["supervisor_rollup_report"] = "supervisor_rollup_report"
    schema_version: str = "1.0"
    contract_version: str = "1.0"
    supervisor: str = Field(min_length=3, max_length=120)
    phase: str = Field(min_length=3, max_length=80)
    subagents_used: list[str] = Field(default_factory=list, max_length=4)
    synthesis: str = Field(min_length=12, max_length=4000)
    validated_findings: list[ReportFinding] = Field(default_factory=list, max_length=10)
    decisions_proposed: list[DecisionPacket] = Field(default_factory=list, max_length=8)
    decisions_to_arbitrate: list[str] = Field(default_factory=list, max_length=8)
    risks: list[str] = Field(default_factory=list, max_length=10)
    blockers: list[str] = Field(default_factory=list, max_length=8)
    open_questions: list[str] = Field(default_factory=list, max_length=8)
    artifacts_created: list[ArtifactCreated] = Field(default_factory=list, max_length=8)
    second_brain_candidates: list[SecondBrainCandidate] = Field(default_factory=list, max_length=8)
    recommended_next_action: str = Field(min_length=3, max_length=120)

    @field_validator("subagents_used", "decisions_to_arbitrate", "risks", "blockers", "open_questions")
    @classmethod
    def normalize_rollup_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class ReviewReport(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["review_report"] = "review_report"
    schema_version: str = "1.0"
    contract_version: str = "1.0"
    contradictions: list[str] = Field(default_factory=list, max_length=8)
    risks: list[str] = Field(default_factory=list, max_length=10)
    missing_elements: list[str] = Field(default_factory=list, max_length=8)
    overall_signal: Literal["ok", "risk", "blocked"]
    rationale: str = Field(min_length=8, max_length=2500)
    recommended_iterations: list[str] = Field(default_factory=list, max_length=8)
    final_recommendation: str = Field(min_length=8, max_length=1200)

    @field_validator("contradictions", "risks", "missing_elements", "recommended_iterations")
    @classmethod
    def normalize_review_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)
