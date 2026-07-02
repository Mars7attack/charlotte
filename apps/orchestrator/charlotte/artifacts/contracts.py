from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _clean_non_empty_strings(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value and value.strip()]


class ArtifactSourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source_type: Literal[
        "work_session",
        "agent_session",
        "decision",
        "role_snapshot",
        "goal",
        "artifact",
        "discussion",
        "context_pack",
        "workflow_action",
    ]
    source_id: str = Field(min_length=2, max_length=120)
    output_contract: str | None = Field(default=None, max_length=120)
    validation_status: str | None = Field(default=None, max_length=32)
    content_hash: str = Field(min_length=8, max_length=128)
    label: str | None = Field(default=None, max_length=180)
    summary: str | None = Field(default=None, max_length=600)


class ArtifactRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["artifact"] = "artifact"
    schema_version: str = "1.0"
    contract_version: str = "1.0"
    id: str
    run_id: str
    goal_id: str | None = None
    workflow_action_id: str | None = None
    name: str = Field(min_length=3, max_length=180)
    artifact_key: str = Field(min_length=3, max_length=120)
    artifact_type: str = Field(min_length=3, max_length=80)
    status: str = Field(min_length=3, max_length=40)
    owner_agent_id: str | None = None
    current_version_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class ArtifactVersionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["artifact_version"] = "artifact_version"
    schema_version: str = "1.0"
    contract_version: str = "1.0"
    id: str
    artifact_id: str
    version_number: int = Field(ge=1)
    title: str = Field(min_length=3, max_length=180)
    content: str = Field(min_length=12)
    content_format: Literal["markdown", "json"]
    content_hash: str = Field(min_length=8, max_length=128)
    dedupe_key: str = Field(min_length=8, max_length=256)
    source_hash: str = Field(min_length=8, max_length=128)
    summary: str = Field(min_length=8, max_length=1200)
    source_refs: list[ArtifactSourceRef] = Field(default_factory=list, max_length=32)
    structured_payload: dict[str, Any] | None = None
    validation_payload: dict[str, Any] | None = None
    validation_status: Literal["valid", "invalid"] | None = None
    validation_errors: list[dict[str, Any]] | None = None
    created_by_agent_id: str | None = None
    source_workflow_action_id: str | None = None
    source_work_session_id: str | None = None
    source_agent_session_id: str | None = None
    source_context_pack_id: str | None = None
    source_model_call_id: str | None = None
    created_at: datetime


class ArtifactContractBase(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_version: str = "1.0"
    contract_version: str = "1.0"
    artifact_type: str = Field(min_length=3, max_length=80)
    title: str = Field(min_length=3, max_length=180)
    summary: str = Field(min_length=12, max_length=3000)
    source_refs: list[ArtifactSourceRef] = Field(default_factory=list, max_length=32)
    decisions_referenced: list[str] = Field(default_factory=list, max_length=20)
    open_questions: list[str] = Field(default_factory=list, max_length=16)
    risks: list[str] = Field(default_factory=list, max_length=16)
    generated_at: datetime

    @field_validator("decisions_referenced", "open_questions", "risks")
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class ProjectBriefArtifact(ArtifactContractBase):
    schema_name: Literal["project_brief_artifact"] = "project_brief_artifact"
    artifact_type: Literal["project_brief"] = "project_brief"
    problem_statement: str = Field(min_length=12, max_length=2400)
    target_users: list[str] = Field(default_factory=list, max_length=8)
    value_proposition: str = Field(min_length=12, max_length=2000)
    product_hypothesis: str = Field(min_length=12, max_length=2000)
    mvp_summary: str = Field(min_length=12, max_length=2000)
    key_technical_assumptions: list[str] = Field(default_factory=list, max_length=10)
    key_decisions: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("target_users", "key_technical_assumptions", "key_decisions")
    @classmethod
    def normalize_string_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class ProductScopeMvpArtifact(ArtifactContractBase):
    schema_name: Literal["product_scope_mvp_artifact"] = "product_scope_mvp_artifact"
    artifact_type: Literal["product_scope_mvp"] = "product_scope_mvp"
    target_persona: str = Field(min_length=8, max_length=1000)
    user_problems: list[str] = Field(default_factory=list, max_length=12)
    must_have_features: list[str] = Field(default_factory=list, max_length=12)
    should_have_features: list[str] = Field(default_factory=list, max_length=12)
    nice_to_have_features: list[str] = Field(default_factory=list, max_length=12)
    non_goals: list[str] = Field(default_factory=list, max_length=12)
    user_stories: list[str] = Field(default_factory=list, max_length=12)
    acceptance_criteria: list[str] = Field(default_factory=list, max_length=12)
    product_risks: list[str] = Field(default_factory=list, max_length=12)
    decisions_and_open_questions: list[str] = Field(default_factory=list, max_length=16)

    @field_validator(
        "user_problems",
        "must_have_features",
        "should_have_features",
        "nice_to_have_features",
        "non_goals",
        "user_stories",
        "acceptance_criteria",
        "product_risks",
        "decisions_and_open_questions",
    )
    @classmethod
    def normalize_scope_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class TechnicalArchitectureBriefArtifact(ArtifactContractBase):
    schema_name: Literal["technical_architecture_brief_artifact"] = "technical_architecture_brief_artifact"
    artifact_type: Literal["technical_architecture_brief"] = "technical_architecture_brief"
    architecture_summary: str = Field(min_length=12, max_length=2400)
    proposed_stack: list[str] = Field(default_factory=list, max_length=12)
    main_components: list[str] = Field(default_factory=list, max_length=12)
    data_model_assumptions: list[str] = Field(default_factory=list, max_length=12)
    integration_assumptions: list[str] = Field(default_factory=list, max_length=12)
    operational_constraints: list[str] = Field(default_factory=list, max_length=12)
    security_constraints: list[str] = Field(default_factory=list, max_length=12)
    technical_risks: list[str] = Field(default_factory=list, max_length=12)
    technical_decisions: list[str] = Field(default_factory=list, max_length=12)

    @field_validator(
        "proposed_stack",
        "main_components",
        "data_model_assumptions",
        "integration_assumptions",
        "operational_constraints",
        "security_constraints",
        "technical_risks",
        "technical_decisions",
    )
    @classmethod
    def normalize_architecture_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class TestStrategyDraftArtifact(ArtifactContractBase):
    schema_name: Literal["test_strategy_draft_artifact"] = "test_strategy_draft_artifact"
    artifact_type: Literal["test_strategy_draft"] = "test_strategy_draft"
    test_goals: list[str] = Field(default_factory=list, max_length=12)
    unit_test_scope: list[str] = Field(default_factory=list, max_length=12)
    integration_test_scope: list[str] = Field(default_factory=list, max_length=12)
    e2e_test_scope: list[str] = Field(default_factory=list, max_length=12)
    mocked_openrouter_strategy: str = Field(min_length=12, max_length=1600)
    manual_real_openrouter_validation: list[str] = Field(default_factory=list, max_length=12)
    dashboard_verification: list[str] = Field(default_factory=list, max_length=12)
    data_and_migration_checks: list[str] = Field(default_factory=list, max_length=12)
    known_gaps: list[str] = Field(default_factory=list, max_length=12)

    @field_validator(
        "test_goals",
        "unit_test_scope",
        "integration_test_scope",
        "e2e_test_scope",
        "manual_real_openrouter_validation",
        "dashboard_verification",
        "data_and_migration_checks",
        "known_gaps",
    )
    @classmethod
    def normalize_test_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class DecisionLogEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    decision_id: str
    title: str = Field(min_length=3, max_length=180)
    status: str = Field(min_length=3, max_length=40)
    owner: str = Field(min_length=2, max_length=120)
    rationale: str = Field(min_length=8, max_length=2400)
    alternatives_considered: list[str] = Field(default_factory=list, max_length=8)
    risks: list[str] = Field(default_factory=list, max_length=10)
    impacted_goals: list[str] = Field(default_factory=list, max_length=12)
    impacted_artifacts: list[str] = Field(default_factory=list, max_length=12)
    supersession_links: list[str] = Field(default_factory=list, max_length=4)
    source_decision_ids: list[str] = Field(default_factory=list, max_length=4)

    @field_validator(
        "alternatives_considered",
        "risks",
        "impacted_goals",
        "impacted_artifacts",
        "supersession_links",
        "source_decision_ids",
    )
    @classmethod
    def normalize_entry_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class DecisionTypeGroup(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    decision_type: str = Field(min_length=3, max_length=80)
    entries: list[DecisionLogEntry] = Field(default_factory=list, max_length=24)


class DecisionLogArtifact(ArtifactContractBase):
    schema_name: Literal["decision_log_artifact"] = "decision_log_artifact"
    artifact_type: Literal["decision_log"] = "decision_log"
    decisions_by_type: list[DecisionTypeGroup] = Field(default_factory=list, max_length=12)


ARTIFACT_CONTRACT_MODEL_REGISTRY: dict[str, type[BaseModel]] = {
    "artifact": ArtifactRecord,
    "artifact_version": ArtifactVersionRecord,
    "project_brief_artifact": ProjectBriefArtifact,
    "product_scope_mvp_artifact": ProductScopeMvpArtifact,
    "technical_architecture_brief_artifact": TechnicalArchitectureBriefArtifact,
    "test_strategy_draft_artifact": TestStrategyDraftArtifact,
    "decision_log_artifact": DecisionLogArtifact,
}


ARTIFACT_CONTRACT_SCHEMA_FILES: dict[str, str] = {
    "artifact": "artifact.schema.json",
    "artifact_version": "artifact_version.schema.json",
    "project_brief_artifact": "project_brief_artifact.schema.json",
    "product_scope_mvp_artifact": "product_scope_mvp_artifact.schema.json",
    "technical_architecture_brief_artifact": "technical_architecture_brief_artifact.schema.json",
    "test_strategy_draft_artifact": "test_strategy_draft_artifact.schema.json",
    "decision_log_artifact": "decision_log_artifact.schema.json",
}


@dataclass(frozen=True, slots=True)
class ArtifactTypeSpec:
    artifact_key: str
    artifact_type: str
    contract_name: str
    display_name: str
    owner_role: str
    goal_title: str
    description: str


ARTIFACT_SPECS: tuple[ArtifactTypeSpec, ...] = (
    ArtifactTypeSpec(
        artifact_key="01_project_brief",
        artifact_type="project_brief",
        contract_name="project_brief_artifact",
        display_name="01 Project Brief",
        owner_role="project_director",
        goal_title="Artifact generation for 01 Project Brief",
        description="Generate the first project brief by consolidating Phase 03 product, CTO, decision, and snapshot sources.",
    ),
    ArtifactTypeSpec(
        artifact_key="02_product_scope_mvp",
        artifact_type="product_scope_mvp",
        contract_name="product_scope_mvp_artifact",
        display_name="02 Product Scope MVP",
        owner_role="product_supervisor",
        goal_title="Artifact generation for 02 Product Scope MVP",
        description="Generate the first product scope artifact from validated product and control-plane sources.",
    ),
    ArtifactTypeSpec(
        artifact_key="03_technical_architecture_brief",
        artifact_type="technical_architecture_brief",
        contract_name="technical_architecture_brief_artifact",
        display_name="03 Technical Architecture Brief",
        owner_role="cto_supervisor",
        goal_title="Artifact generation for 03 Technical Architecture Brief",
        description="Generate the first technical architecture brief from CTO, decision, and snapshot sources.",
    ),
    ArtifactTypeSpec(
        artifact_key="04_test_strategy_draft",
        artifact_type="test_strategy_draft",
        contract_name="test_strategy_draft_artifact",
        display_name="04 Test Strategy Draft",
        owner_role="cto_supervisor",
        goal_title="Artifact generation for 04 Test Strategy Draft",
        description="Generate the first test strategy draft from CTO, review, and observability sources.",
    ),
    ArtifactTypeSpec(
        artifact_key="05_decision_log",
        artifact_type="decision_log",
        contract_name="decision_log_artifact",
        display_name="05 Decision Log",
        owner_role="project_director",
        goal_title="Artifact generation for 05 Decision Log",
        description="Generate the first decision log by consolidating persistent Decision Packets and impacted artifacts.",
    ),
)


def artifact_spec_by_key(artifact_key: str) -> ArtifactTypeSpec:
    for spec in ARTIFACT_SPECS:
        if spec.artifact_key == artifact_key:
            return spec
    raise KeyError(f"Unknown artifact key: {artifact_key}")


def artifact_spec_by_type(artifact_type: str) -> ArtifactTypeSpec:
    for spec in ARTIFACT_SPECS:
        if spec.artifact_type == artifact_type:
            return spec
    raise KeyError(f"Unknown artifact type: {artifact_type}")
