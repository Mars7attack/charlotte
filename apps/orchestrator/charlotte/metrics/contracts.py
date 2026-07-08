from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


METRICS_CONTRACT_VERSION = "phase10.v1"

SUPPORTED_METRIC_SCOPES = {
    "run",
    "agent",
    "goal",
    "work_session",
    "artifact",
    "discussion",
    "sandbox",
    "tool",
    "model",
    "second_brain",
    "context",
}

AUDIT_EVENT_TYPES = {
    "metrics_snapshot_requested",
    "metrics_snapshot_created",
    "metrics_snapshot_reused",
    "metrics_snapshot_superseded",
    "metrics_snapshot_failed",
    "run_export_created",
    "run_comparison_created",
}


class MetricsSnapshotPayload(BaseModel):
    model_config = ConfigDict(extra="allow")

    schema_name: Literal["metrics_snapshot"] = "metrics_snapshot"
    schema_version: str = METRICS_CONTRACT_VERSION
    run_id: str
    scope_type: str
    scope_id: str
    source_hash: str
    generated_at: datetime
    totals: dict[str, Any] = Field(default_factory=dict)
    model_metrics: dict[str, Any] = Field(default_factory=dict)
    tool_metrics: dict[str, Any] = Field(default_factory=dict)
    sandbox_metrics: dict[str, Any] = Field(default_factory=dict)
    agent_metrics: dict[str, Any] = Field(default_factory=dict)
    goal_metrics: dict[str, Any] = Field(default_factory=dict)
    discussion_metrics: dict[str, Any] = Field(default_factory=dict)
    artifact_metrics: dict[str, Any] = Field(default_factory=dict)
    decision_metrics: dict[str, Any] = Field(default_factory=dict)
    contradiction_metrics: dict[str, Any] = Field(default_factory=dict)
    second_brain_metrics: dict[str, Any] = Field(default_factory=dict)
    context_metrics: dict[str, Any] = Field(default_factory=dict)
    finalization_metrics: dict[str, Any] = Field(default_factory=dict)
    quality_signal: dict[str, Any] = Field(default_factory=dict)
    source_manifest: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class MetricsReportExport(BaseModel):
    schema_name: Literal["metrics_report"] = "metrics_report"
    schema_version: str = METRICS_CONTRACT_VERSION
    run_id: str
    generated_at: datetime
    source_snapshot_id: str | None = None
    totals: dict[str, Any] = Field(default_factory=dict)
    model_metrics: dict[str, Any] = Field(default_factory=dict)
    tool_metrics: dict[str, Any] = Field(default_factory=dict)
    sandbox_metrics: dict[str, Any] = Field(default_factory=dict)
    agent_metrics: dict[str, Any] = Field(default_factory=dict)
    goal_metrics: dict[str, Any] = Field(default_factory=dict)
    discussion_metrics: dict[str, Any] = Field(default_factory=dict)
    artifact_metrics: dict[str, Any] = Field(default_factory=dict)
    decision_metrics: dict[str, Any] = Field(default_factory=dict)
    contradiction_metrics: dict[str, Any] = Field(default_factory=dict)
    second_brain_metrics: dict[str, Any] = Field(default_factory=dict)
    context_metrics: dict[str, Any] = Field(default_factory=dict)
    finalization_metrics: dict[str, Any] = Field(default_factory=dict)
    quality_signal: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class TimelineExport(BaseModel):
    schema_name: Literal["timeline_export"] = "timeline_export"
    schema_version: str = METRICS_CONTRACT_VERSION
    run_id: str
    generated_at: datetime
    include_audit_events: bool = False
    event_count: int
    events: list[dict[str, Any]]
    warnings: list[str] = Field(default_factory=list)


class DecisionLogExport(BaseModel):
    schema_name: Literal["decision_log"] = "decision_log"
    schema_version: str = METRICS_CONTRACT_VERSION
    run_id: str
    generated_at: datetime
    decisions: list[dict[str, Any]]
    warnings: list[str] = Field(default_factory=list)


class SecondBrainCandidatesExport(BaseModel):
    schema_name: Literal["second_brain_candidates"] = "second_brain_candidates"
    schema_version: str = METRICS_CONTRACT_VERSION
    run_id: str
    generated_at: datetime
    knowledge_atoms: list[dict[str, Any]]
    updates: list[dict[str, Any]]
    note_refs: list[dict[str, Any]]
    warnings: list[str] = Field(default_factory=list)


class ArtifactBundleManifestExport(BaseModel):
    schema_name: Literal["artifact_bundle_manifest"] = "artifact_bundle_manifest"
    schema_version: str = METRICS_CONTRACT_VERSION
    run_id: str
    generated_at: datetime
    artifacts: list[dict[str, Any]]
    warnings: list[str] = Field(default_factory=list)


class RunJsonExport(BaseModel):
    schema_name: Literal["run_json_export"] = "run_json_export"
    schema_version: str = METRICS_CONTRACT_VERSION
    run_id: str
    generated_at: datetime
    run: dict[str, Any] = Field(default_factory=dict)
    goals: list[dict[str, Any]] = Field(default_factory=list)
    workflow_actions: list[dict[str, Any]] = Field(default_factory=list)
    artifacts: list[dict[str, Any]] = Field(default_factory=list)
    metrics_snapshot: dict[str, Any] | None = None
    warnings: list[str] = Field(default_factory=list)


class ArtifactBundleExport(BaseModel):
    schema_name: Literal["artifact_bundle"] = "artifact_bundle"
    schema_version: str = METRICS_CONTRACT_VERSION
    run_id: str
    generated_at: datetime
    manifest: dict[str, Any] = Field(default_factory=dict)
    artifacts: list[dict[str, Any]] = Field(default_factory=list)
    exports: dict[str, Any] = Field(default_factory=dict)
    checksums: dict[str, str] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class RunComparisonExport(BaseModel):
    schema_name: Literal["run_comparison"] = "run_comparison"
    schema_version: str = METRICS_CONTRACT_VERSION
    generated_at: datetime
    run_ids: list[str]
    source_snapshot_ids: dict[str, str | None]
    rows: list[dict[str, Any]]
    warnings: list[str] = Field(default_factory=list)
