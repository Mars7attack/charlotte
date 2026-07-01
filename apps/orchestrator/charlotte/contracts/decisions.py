from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


DECISION_TYPES = (
    "product",
    "technical",
    "marketing",
    "architecture",
    "workflow",
    "sandbox",
    "context",
    "second_brain",
)

DECISION_STATUSES = ("proposed", "validated", "rejected", "superseded", "deprecated")


def _clean_non_empty_strings(values: list[str]) -> list[str]:
    cleaned = [value.strip() for value in values if value and value.strip()]
    return cleaned


class DecisionPacket(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["decision_packet"] = "decision_packet"
    schema_version: str = "1.0"
    contract_version: str = "1.0"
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
    status: Literal["proposed", "validated", "rejected", "superseded", "deprecated"] = "proposed"
    owner: str = Field(min_length=3, max_length=120)
    rationale: str = Field(min_length=8, max_length=3000)
    alternatives_considered: list[str] = Field(default_factory=list, max_length=6)
    risks: list[str] = Field(default_factory=list, max_length=10)
    impacted_artifacts: list[str] = Field(default_factory=list, max_length=10)
    impacted_goals: list[str] = Field(default_factory=list, max_length=10)
    supersedes_decision_id: str | None = None

    @field_validator("alternatives_considered", "risks", "impacted_artifacts", "impacted_goals")
    @classmethod
    def normalize_string_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)
