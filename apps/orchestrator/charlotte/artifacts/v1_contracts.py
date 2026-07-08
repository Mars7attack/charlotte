from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _clean_non_empty_strings(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value and value.strip()]


class V1ArtifactSourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source_type: Literal[
        "work_session",
        "agent_session",
        "run",
        "decision",
        "role_snapshot",
        "goal",
        "artifact",
        "discussion",
        "context_pack",
        "workflow_action",
        "metrics_snapshot",
        "event",
        "model_call",
        "tool_call",
        "sandbox_session",
        "repo_task",
        "knowledge_atom",
        "second_brain_update",
    ]
    source_id: str = Field(min_length=2, max_length=120)
    output_contract: str | None = Field(default=None, max_length=120)
    validation_status: str | None = Field(default=None, max_length=32)
    content_hash: str = Field(min_length=8, max_length=128)
    label: str | None = Field(default=None, max_length=180)
    summary: str | None = Field(default=None, max_length=600)


class ArtifactReadiness(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_name: Literal["artifact_readiness"] = "artifact_readiness"
    schema_version: str = "phase06.v1"
    contract_version: str = "1.0"
    artifact_key: str = Field(min_length=3, max_length=120)
    canonical_key: str = Field(min_length=3, max_length=120)
    artifact_family: Literal["phase04", "v1", "supporting"] = "v1"
    readiness_status: Literal[
        "draft",
        "needs_review",
        "reviewed",
        "needs_revision",
        "ready_for_finalization",
        "blocked",
        "failed",
        "superseded",
    ]
    readiness_blockers: list[str] = Field(default_factory=list, max_length=16)
    known_gaps: list[str] = Field(default_factory=list, max_length=16)
    source_coverage: list[str] = Field(default_factory=list, max_length=24)
    current_version_id: str | None = None

    @field_validator("readiness_blockers", "known_gaps", "source_coverage")
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class V1ArtifactContractBase(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_version: str = "phase06.v1"
    contract_version: str = "1.0"
    artifact_key: str = Field(min_length=3, max_length=120)
    artifact_family: Literal["phase04", "v1", "supporting"] = "v1"
    rendered_filename: str = Field(min_length=8, max_length=180)
    title: str = Field(min_length=3, max_length=180)
    summary: str = Field(min_length=12, max_length=3200)
    source_refs: list[V1ArtifactSourceRef] = Field(default_factory=list, max_length=48)
    source_hash: str = Field(min_length=8, max_length=128)
    decisions_referenced: list[str] = Field(default_factory=list, max_length=32)
    assumptions: list[str] = Field(default_factory=list, max_length=16)
    open_questions: list[str] = Field(default_factory=list, max_length=16)
    known_gaps: list[str] = Field(default_factory=list, max_length=16)
    readiness_status: Literal[
        "draft",
        "needs_review",
        "reviewed",
        "needs_revision",
        "ready_for_finalization",
        "blocked",
        "failed",
        "superseded",
    ]
    readiness_blockers: list[str] = Field(default_factory=list, max_length=16)
    generated_from_workflow_action_id: str | None = None
    generated_from_context_pack_id: str | None = None
    generated_at: datetime

    @field_validator(
        "decisions_referenced",
        "assumptions",
        "open_questions",
        "known_gaps",
        "readiness_blockers",
    )
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class PrdArtifact(V1ArtifactContractBase):
    schema_name: Literal["prd_artifact"] = "prd_artifact"
    artifact_type: Literal["prd"] = "prd"
    problem_statement: str = Field(min_length=12, max_length=2400)
    target_users: list[str] = Field(default_factory=list, max_length=12)
    personas: list[str] = Field(default_factory=list, max_length=12)
    user_problems: list[str] = Field(default_factory=list, max_length=16)
    value_proposition: str = Field(min_length=12, max_length=2200)
    product_goals: list[str] = Field(default_factory=list, max_length=12)
    non_goals: list[str] = Field(default_factory=list, max_length=12)
    mvp_scope: list[str] = Field(default_factory=list, max_length=16)
    user_stories: list[str] = Field(default_factory=list, max_length=16)
    acceptance_criteria: list[str] = Field(default_factory=list, max_length=16)
    success_metrics: list[str] = Field(default_factory=list, max_length=12)
    constraints: list[str] = Field(default_factory=list, max_length=16)
    dependencies: list[str] = Field(default_factory=list, max_length=16)
    risks: list[str] = Field(default_factory=list, max_length=16)

    @field_validator(
        "target_users",
        "personas",
        "user_problems",
        "product_goals",
        "non_goals",
        "mvp_scope",
        "user_stories",
        "acceptance_criteria",
        "success_metrics",
        "constraints",
        "dependencies",
        "risks",
    )
    @classmethod
    def normalize_prd_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class TechSpecArtifact(V1ArtifactContractBase):
    schema_name: Literal["tech_spec_artifact"] = "tech_spec_artifact"
    artifact_type: Literal["tech_spec"] = "tech_spec"
    architecture_summary: str = Field(min_length=12, max_length=2800)
    proposed_stack: list[str] = Field(default_factory=list, max_length=16)
    components: list[str] = Field(default_factory=list, max_length=16)
    data_model_assumptions: list[str] = Field(default_factory=list, max_length=16)
    api_assumptions: list[str] = Field(default_factory=list, max_length=16)
    orchestration_assumptions: list[str] = Field(default_factory=list, max_length=16)
    integrations: list[str] = Field(default_factory=list, max_length=16)
    security_and_privacy_constraints: list[str] = Field(default_factory=list, max_length=16)
    operational_constraints: list[str] = Field(default_factory=list, max_length=16)
    testing_strategy: list[str] = Field(default_factory=list, max_length=16)
    known_technical_gaps: list[str] = Field(default_factory=list, max_length=16)
    risks: list[str] = Field(default_factory=list, max_length=16)

    @field_validator(
        "proposed_stack",
        "components",
        "data_model_assumptions",
        "api_assumptions",
        "orchestration_assumptions",
        "integrations",
        "security_and_privacy_constraints",
        "operational_constraints",
        "testing_strategy",
        "known_technical_gaps",
        "risks",
    )
    @classmethod
    def normalize_tech_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class MarketingPlanArtifact(V1ArtifactContractBase):
    schema_name: Literal["marketing_plan_artifact"] = "marketing_plan_artifact"
    artifact_type: Literal["marketing_plan"] = "marketing_plan"
    target_segment: list[str] = Field(default_factory=list, max_length=12)
    positioning: str = Field(min_length=12, max_length=2200)
    promise: str = Field(min_length=12, max_length=1200)
    messaging_pillars: list[str] = Field(default_factory=list, max_length=12)
    light_competitive_assumptions: list[str] = Field(default_factory=list, max_length=12)
    acquisition_channels: list[str] = Field(default_factory=list, max_length=12)
    launch_messages: list[str] = Field(default_factory=list, max_length=12)
    landing_page_copy_text: list[str] = Field(default_factory=list, max_length=16)
    content_ideas: list[str] = Field(default_factory=list, max_length=16)
    marketing_risks: list[str] = Field(default_factory=list, max_length=16)

    @field_validator(
        "target_segment",
        "messaging_pillars",
        "light_competitive_assumptions",
        "acquisition_channels",
        "launch_messages",
        "landing_page_copy_text",
        "content_ideas",
        "marketing_risks",
    )
    @classmethod
    def normalize_marketing_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class BacklogArtifact(V1ArtifactContractBase):
    schema_name: Literal["backlog_artifact"] = "backlog_artifact"
    artifact_type: Literal["backlog"] = "backlog"
    epics: list[str] = Field(default_factory=list, max_length=16)
    user_stories: list[str] = Field(default_factory=list, max_length=24)
    priority: list[str] = Field(default_factory=list, max_length=16)
    acceptance_criteria: list[str] = Field(default_factory=list, max_length=24)
    dependencies: list[str] = Field(default_factory=list, max_length=16)
    risks: list[str] = Field(default_factory=list, max_length=16)
    suggested_milestones: list[str] = Field(default_factory=list, max_length=16)
    out_of_scope: list[str] = Field(default_factory=list, max_length=16)
    linked_prd_sections: list[str] = Field(default_factory=list, max_length=16)
    linked_tech_constraints: list[str] = Field(default_factory=list, max_length=16)

    @field_validator(
        "epics",
        "user_stories",
        "priority",
        "acceptance_criteria",
        "dependencies",
        "risks",
        "suggested_milestones",
        "out_of_scope",
        "linked_prd_sections",
        "linked_tech_constraints",
    )
    @classmethod
    def normalize_backlog_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class RiskReviewArtifact(V1ArtifactContractBase):
    schema_name: Literal["risk_review_artifact"] = "risk_review_artifact"
    artifact_type: Literal["risk_review"] = "risk_review"
    product_risks: list[str] = Field(default_factory=list, max_length=16)
    technical_risks: list[str] = Field(default_factory=list, max_length=16)
    marketing_risks: list[str] = Field(default_factory=list, max_length=16)
    execution_risks: list[str] = Field(default_factory=list, max_length=16)
    cost_and_timing_risks: list[str] = Field(default_factory=list, max_length=16)
    quality_risks: list[str] = Field(default_factory=list, max_length=16)
    unresolved_contradictions: list[str] = Field(default_factory=list, max_length=16)
    severity: list[str] = Field(default_factory=list, max_length=16)
    mitigation_options: list[str] = Field(default_factory=list, max_length=16)
    owner_or_recommended_owner: list[str] = Field(default_factory=list, max_length=16)
    escalation_needs: list[str] = Field(default_factory=list, max_length=16)

    @field_validator(
        "product_risks",
        "technical_risks",
        "marketing_risks",
        "execution_risks",
        "cost_and_timing_risks",
        "quality_risks",
        "unresolved_contradictions",
        "severity",
        "mitigation_options",
        "owner_or_recommended_owner",
        "escalation_needs",
    )
    @classmethod
    def normalize_risk_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class FinalReportReadinessArtifact(V1ArtifactContractBase):
    schema_name: Literal["final_report_readiness"] = "final_report_readiness"
    artifact_type: Literal["final_report_readiness"] = "final_report_readiness"
    artifacts_present: list[str] = Field(default_factory=list, max_length=24)
    artifacts_missing: list[str] = Field(default_factory=list, max_length=24)
    readiness_per_artifact: list[ArtifactReadiness] = Field(default_factory=list, max_length=24)
    required_goals_status: list[str] = Field(default_factory=list, max_length=24)
    unresolved_blockers: list[str] = Field(default_factory=list, max_length=24)
    unresolved_arbitration_needs: list[str] = Field(default_factory=list, max_length=16)
    unresolved_source_gaps: list[str] = Field(default_factory=list, max_length=24)
    quality_signals: list[str] = Field(default_factory=list, max_length=16)
    final_report_sections_draftable: list[str] = Field(default_factory=list, max_length=16)
    final_report_sections_blocked: list[str] = Field(default_factory=list, max_length=16)
    recommended_next_actions: list[str] = Field(default_factory=list, max_length=16)
    final_validation_statement: str = Field(min_length=12, max_length=1200)

    @field_validator(
        "artifacts_present",
        "artifacts_missing",
        "required_goals_status",
        "unresolved_blockers",
        "unresolved_arbitration_needs",
        "unresolved_source_gaps",
        "quality_signals",
        "final_report_sections_draftable",
        "final_report_sections_blocked",
        "recommended_next_actions",
    )
    @classmethod
    def normalize_readiness_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)


class FinalReportArtifact(V1ArtifactContractBase):
    schema_name: Literal["final_report_artifact"] = "final_report_artifact"
    schema_version: str = "phase10.v1"
    artifact_type: Literal["final_report"] = "final_report"
    concept: str = Field(min_length=12, max_length=3200)
    mvp_and_scope: list[str] = Field(default_factory=list, max_length=24)
    architecture: list[str] = Field(default_factory=list, max_length=24)
    marketing: list[str] = Field(default_factory=list, max_length=24)
    backlog: list[str] = Field(default_factory=list, max_length=32)
    risks: list[str] = Field(default_factory=list, max_length=32)
    decisions: list[str] = Field(default_factory=list, max_length=32)
    metrics: list[str] = Field(default_factory=list, max_length=24)
    timeline: list[str] = Field(default_factory=list, max_length=24)
    prototypes_and_github: list[str] = Field(default_factory=list, max_length=16)
    second_brain_candidates: list[str] = Field(default_factory=list, max_length=24)
    limitations: list[str] = Field(default_factory=list, max_length=24)
    final_review: dict[str, str] = Field(default_factory=dict)
    project_director_validation: dict[str, str] = Field(default_factory=dict)

    @field_validator(
        "mvp_and_scope",
        "architecture",
        "marketing",
        "backlog",
        "risks",
        "decisions",
        "metrics",
        "timeline",
        "prototypes_and_github",
        "second_brain_candidates",
        "limitations",
    )
    @classmethod
    def normalize_final_report_lists(cls, value: list[str]) -> list[str]:
        return _clean_non_empty_strings(value)
