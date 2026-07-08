from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Index, Numeric, Text, UniqueConstraint, event, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, Uuid

from charlotte.persistence.db import Base


def now_utc() -> datetime:
    return datetime.now(UTC)


JSON_VARIANT = JSON().with_variant(JSONB(), "postgresql")
UUIDColumn = Uuid(as_uuid=False)


def enum_type(enum_cls: type[Enum]) -> SAEnum:
    return SAEnum(
        enum_cls,
        name=enum_cls.__name__,
        values_callable=lambda values: [item.value for item in values],
    )


class RunStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentSessionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ValidationStatus(str, Enum):
    VALID = "valid"
    INVALID = "invalid"


class GoalStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    NEEDS_INPUT = "needs_input"
    NEEDS_REVIEW = "needs_review"
    NEEDS_ARBITRATION = "needs_arbitration"
    VALIDATED = "validated"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"
    CANCELLED = "cancelled"


class GoalPriority(str, Enum):
    REQUIRED = "required"
    RECOMMENDED = "recommended"
    OPTIONAL = "optional"
    EXPERIMENTAL = "experimental"


class EventType(str, Enum):
    RUN_CREATED = "run_created"
    AGENT_REGISTRY_LOADED = "agent_registry_loaded"
    GOAL_CREATED = "goal_created"
    GOAL_CHILD_CREATED = "goal_child_created"
    RUN_STARTED = "run_started"
    GOAL_STATUS_CHANGED = "goal_status_changed"
    GOAL_BLOCKER_ADDED = "goal_blocker_added"
    CONTEXT_PACK_CREATED = "context_pack_created"
    MODEL_ROUTED = "model_routed"
    AGENT_STARTED = "agent_started"
    AGENT_SESSION_STARTED = "agent_session_started"
    MODEL_CALL_STARTED = "model_call_started"
    MODEL_CALL_COMPLETED = "model_call_completed"
    MODEL_CALL_FAILED = "model_call_failed"
    AGENT_COMPLETED = "agent_completed"
    AGENT_SESSION_COMPLETED = "agent_session_completed"
    AGENT_SESSION_FAILED = "agent_session_failed"
    AGENT_OUTPUT_VALIDATED = "agent_output_validated"
    AGENT_OUTPUT_VALIDATION_FAILED = "agent_output_validation_failed"
    SANDBOX_SESSION_STARTED = "sandbox_session_started"
    CAPABILITY_GRANT_CREATED = "capability_grant_created"
    SANDBOX_COMMAND_EXECUTED = "sandbox_command_executed"
    KNOWLEDGE_ATOM_CREATED = "knowledge_atom_created"
    KNOWLEDGE_ATOM_CANDIDATE_CREATED = "knowledge_atom_candidate_created"
    KNOWLEDGE_ATOM_ACCEPTED = "knowledge_atom_accepted"
    KNOWLEDGE_ATOM_SKIPPED = "knowledge_atom_skipped"
    SECOND_BRAIN_BOOT_CONTEXT_CREATED = "second_brain_boot_context_created"
    SECOND_BRAIN_SEARCH_EXECUTED = "second_brain_search_executed"
    SECOND_BRAIN_UPDATE_REQUESTED = "second_brain_update_requested"
    SECOND_BRAIN_UPDATE_CREATED = "second_brain_update_created"
    SECOND_BRAIN_UPDATE_SKIPPED = "second_brain_update_skipped"
    SECOND_BRAIN_UPDATE_STARTED = "second_brain_update_started"
    SECOND_BRAIN_UPDATE_COMPLETED = "second_brain_update_completed"
    SECOND_BRAIN_UPDATE_FAILED = "second_brain_update_failed"
    SECOND_BRAIN_NOTE_WRITTEN = "second_brain_note_written"
    SECOND_BRAIN_NOTE_UPDATED = "second_brain_note_updated"
    SECOND_BRAIN_LINK_CREATED = "second_brain_link_created"
    SECOND_BRAIN_MOC_UPDATED = "second_brain_moc_updated"
    SECOND_BRAIN_REFLECT_STARTED = "second_brain_reflect_started"
    SECOND_BRAIN_REFLECT_COMPLETED = "second_brain_reflect_completed"
    SECOND_BRAIN_REFLECT_SKIPPED = "second_brain_reflect_skipped"
    SECOND_BRAIN_REFLECT_FAILED = "second_brain_reflect_failed"
    TRIGGER_CREATED = "trigger_created"
    TRIGGER_RESOLVED = "trigger_resolved"
    WORKFLOW_ACTION_CREATED = "workflow_action_created"
    WORKFLOW_ACTION_STARTED = "workflow_action_started"
    WORKFLOW_ACTION_COMPLETED = "workflow_action_completed"
    WORKFLOW_ACTION_FAILED = "workflow_action_failed"
    WORKFLOW_ACTION_SKIPPED = "workflow_action_skipped"
    WORK_SESSION_STARTED = "work_session_started"
    WORK_SESSION_COMPLETED = "work_session_completed"
    DOMAIN_WORK_SESSION_STARTED = "domain_work_session_started"
    DOMAIN_WORK_SESSION_COMPLETED = "domain_work_session_completed"
    DECISION_PROPOSED = "decision_proposed"
    SUBAGENT_REPORT_CREATED = "subagent_report_created"
    SUPERVISOR_ROLLUP_CREATED = "supervisor_rollup_created"
    REVIEW_REPORT_CREATED = "review_report_created"
    ROLE_SNAPSHOT_CREATED = "role_snapshot_created"
    ARTIFACT_GENERATION_REQUESTED = "artifact_generation_requested"
    ARTIFACT_GENERATION_STARTED = "artifact_generation_started"
    ARTIFACT_CREATED = "artifact_created"
    ARTIFACT_VERSION_CREATED = "artifact_version_created"
    ARTIFACT_GENERATION_SKIPPED = "artifact_generation_skipped"
    ARTIFACT_GENERATION_FAILED = "artifact_generation_failed"
    ARTIFACT_VALIDATED = "artifact_validated"
    ARTIFACT_VALIDATION_FAILED = "artifact_validation_failed"
    ARTIFACT_REVIEW_REQUESTED = "artifact_review_requested"
    ARTIFACT_REVIEW_COMPLETED = "artifact_review_completed"
    REVIEW_REQUESTED = "review_requested"
    REVIEW_STARTED = "review_started"
    REVIEW_SKIPPED = "review_skipped"
    QUALITY_SIGNAL_RECORDED = "quality_signal_recorded"
    CONTRADICTION_DETECTED = "contradiction_detected"
    DISCUSSION_REQUESTED = "discussion_requested"
    DISCUSSION_STARTED = "discussion_started"
    DISCUSSION_ROUND_STARTED = "discussion_round_started"
    DISCUSSION_ROUND_COMPLETED = "discussion_round_completed"
    DISCUSSION_COMPLETED = "discussion_completed"
    CONTEXT_COMPRESSION_REQUESTED = "context_compression_requested"
    CONTEXT_COMPRESSION_STARTED = "context_compression_started"
    CONTEXT_COMPRESSION_COMPLETED = "context_compression_completed"
    CONTEXT_COMPRESSION_SKIPPED = "context_compression_skipped"
    CONTEXT_COMPRESSION_FAILED = "context_compression_failed"
    STATE_DIGEST_CREATED = "state_digest_created"
    STATE_DIGEST_SUPERSEDED = "state_digest_superseded"
    ROLE_SNAPSHOT_SUPERSEDED = "role_snapshot_superseded"
    WORK_SESSION_SUMMARY_CREATED = "work_session_summary_created"
    DISCUSSION_SUMMARY_CREATED = "discussion_summary_created"
    ARTIFACT_SUMMARY_CREATED = "artifact_summary_created"
    DECISION_ARBITRATION_REQUESTED = "decision_arbitration_requested"
    DECISION_ARBITRATION_STARTED = "decision_arbitration_started"
    DECISION_ARBITRATION_COMPLETED = "decision_arbitration_completed"
    DECISION_VALIDATED = "decision_validated"
    DECISION_REJECTED = "decision_rejected"
    DECISION_SUPERSEDED = "decision_superseded"
    ARTIFACT_REVISION_REQUESTED = "artifact_revision_requested"
    ARTIFACT_REVISION_STARTED = "artifact_revision_started"
    ARTIFACT_REVISION_COMPLETED = "artifact_revision_completed"
    ARTIFACT_REVISION_SKIPPED = "artifact_revision_skipped"
    TOOL_CALLED = "tool_called"
    SANDBOX_SESSION_CREATED = "sandbox_session_created"
    SANDBOX_SNAPSHOT_CREATED = "sandbox_snapshot_created"
    SANDBOX_ARTIFACT_CREATED = "sandbox_artifact_created"
    REPO_EXPLORATION_STARTED = "repo_exploration_started"
    REPO_EXPLORATION_COMPLETED = "repo_exploration_completed"
    PROTOTYPE_TASK_STARTED = "prototype_task_started"
    PROTOTYPE_TASK_COMPLETED = "prototype_task_completed"
    GITHUB_OPERATION_COMPLETED = "github_operation_completed"
    CONTROL_LOOP_COMPLETED = "control_loop_completed"
    CONTROL_LOOP_PAUSED = "control_loop_paused"
    METRICS_SNAPSHOT_REQUESTED = "metrics_snapshot_requested"
    METRICS_SNAPSHOT_CREATED = "metrics_snapshot_created"
    METRICS_SNAPSHOT_REUSED = "metrics_snapshot_reused"
    METRICS_SNAPSHOT_SUPERSEDED = "metrics_snapshot_superseded"
    METRICS_SNAPSHOT_FAILED = "metrics_snapshot_failed"
    RUN_EXPORT_CREATED = "run_export_created"
    RUN_COMPARISON_CREATED = "run_comparison_created"
    RUN_FINALIZATION_REQUESTED = "run_finalization_requested"
    RUN_FINALIZATION_STARTED = "run_finalization_started"
    RUN_FINALIZATION_COMPLETED = "run_finalization_completed"
    RUN_FINALIZATION_FAILED = "run_finalization_failed"
    RUN_FINALIZATION_SKIPPED = "run_finalization_skipped"
    RUN_COMPLETED = "run_completed"
    RUN_FAILED = "run_failed"


class ContextPackType(str, Enum):
    TASK = "task"
    CONTINUATION = "continuation"
    SUPERVISOR_REVIEW = "supervisor_review"
    ARTIFACT_GENERATION = "artifact_generation"
    ARTIFACT_REVIEW = "artifact_review"
    DISCUSSION = "discussion"
    ARBITRATION = "arbitration"
    ARTIFACT_REVISION = "artifact_revision"
    MEMORY = "memory"


class ModelCallStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class SandboxSessionStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class SandboxCommandStatus(str, Enum):
    COMPLETED = "completed"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    DENIED = "denied"


class CapabilityGrantStatus(str, Enum):
    GRANTED = "granted"
    DENIED = "denied"


class KnowledgeAtomType(str, Enum):
    DEC = "DEC"
    INV = "INV"
    BRN = "BRN"
    GOT = "GOT"
    PAT = "PAT"
    RUN = "RUN"
    AGT = "AGT"


class KnowledgeAtomStatus(str, Enum):
    CANDIDATE = "candidate"
    CURATED = "curated"
    ACCEPTED = "accepted"
    WRITTEN = "written"
    DUPLICATE = "duplicate"
    SKIPPED = "skipped"
    SUPERSEDED = "superseded"
    REJECTED = "rejected"
    FAILED = "failed"


class SecondBrainUpdateStatus(str, Enum):
    CREATED = "created"
    SKIPPED = "skipped"
    FAILED = "failed"


class TriggerType(str, Enum):
    GOAL_BLOCKED = "goal_blocked"
    GOAL_READY_FOR_REVIEW = "goal_ready_for_review"
    GOAL_NEEDS_ARBITRATION = "goal_needs_arbitration"
    DECISION_PROPOSED = "decision_proposed"
    WORK_SESSION_COMPLETED = "work_session_completed"
    DECISION_VALIDATED = "decision_validated"
    DECISION_SUPERSEDED = "decision_superseded"
    ARTIFACT_VERSION_CREATED = "artifact_version_created"
    REVIEW_REPORT_CREATED = "review_report_created"
    DISCUSSION_COMPLETED = "discussion_completed"
    ARBITRATION_COMPLETED = "arbitration_completed"
    FINAL_REPORT_READINESS_CREATED = "final_report_readiness_created"
    SECOND_BRAIN_UPDATE_REQUESTED = "second_brain_update_requested"
    CONTEXT_COMPRESSION_REQUESTED = "context_compression_requested"
    CONTEXT_BUDGET_PRESSURE = "context_budget_pressure"
    GOAL_NEEDS_REPO_CONTEXT = "goal_needs_repo_context"
    GOAL_NEEDS_PR_CONTEXT = "goal_needs_pr_context"
    TECHNICAL_UNKNOWN_REQUIRES_PROTOTYPE = "technical_unknown_requires_prototype"
    PROTOTYPE_COMPLETED = "prototype_completed"
    PROTOTYPE_FAILED = "prototype_failed"
    REPO_EXPLORATION_COMPLETED = "repo_exploration_completed"
    CONTRADICTION_DETECTED = "contradiction_detected"
    QUALITY_SCORE_BELOW_THRESHOLD = "quality_score_below_threshold"
    DECISION_NEEDS_ARBITRATION = "decision_needs_arbitration"
    ARTIFACT_NEEDS_REVISION = "artifact_needs_revision"
    ALL_REQUIRED_GOALS_VALIDATED = "all_required_goals_validated"


class TriggerStatus(str, Enum):
    OPEN = "open"
    RESOLVED = "resolved"
    IGNORED = "ignored"
    FAILED = "failed"


class WorkflowActionType(str, Enum):
    WORK_SESSION = "work_session"
    ARTIFACT_GENERATION = "artifact_generation"
    REVIEW_TASK = "review_task"
    DECISION_ARBITRATION = "decision_arbitration"
    ARTIFACT_REVISION = "artifact_revision"
    RUN_FINALIZATION = "run_finalization"
    SUBAGENT_TASK = "subagent_task"
    CROSS_TEAM_DISCUSSION = "cross_team_discussion"
    RESEARCH_TASK = "research_task"
    REPO_EXPLORATION = "repo_exploration"
    PROTOTYPE_TASK = "prototype_task"
    CONTEXT_COMPRESSION = "context_compression"
    SECOND_BRAIN_UPDATE = "second_brain_update"


class WorkflowActionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class ArtifactType(str, Enum):
    PROJECT_BRIEF = "project_brief"
    PRODUCT_SCOPE_MVP = "product_scope_mvp"
    TECHNICAL_ARCHITECTURE_BRIEF = "technical_architecture_brief"
    TEST_STRATEGY_DRAFT = "test_strategy_draft"
    DECISION_LOG = "decision_log"
    PRD = "prd"
    TECH_SPEC = "tech_spec"
    MARKETING_PLAN = "marketing_plan"
    BACKLOG = "backlog"
    RISK_REVIEW = "risk_review"
    FINAL_REPORT_READINESS = "final_report_readiness"
    FINAL_REPORT = "final_report"


class ArtifactStatus(str, Enum):
    DRAFT = "draft"
    NEEDS_REVIEW = "needs_review"
    REVIEWED = "reviewed"
    NEEDS_REVISION = "needs_revision"
    READY_FOR_FINALIZATION = "ready_for_finalization"
    BLOCKED = "blocked"
    SUPERSEDED = "superseded"
    FAILED = "failed"


class ArtifactContentFormat(str, Enum):
    MARKDOWN = "markdown"
    JSON = "json"


class WorkSessionStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DecisionStatus(str, Enum):
    PROPOSED = "proposed"
    VALIDATED = "validated"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"
    DEPRECATED = "deprecated"


class DecisionType(str, Enum):
    PRODUCT = "product"
    TECHNICAL = "technical"
    MARKETING = "marketing"
    ARCHITECTURE = "architecture"
    WORKFLOW = "workflow"
    SANDBOX = "sandbox"
    CONTEXT = "context"
    SECOND_BRAIN = "second_brain"


class RoleSnapshotRole(str, Enum):
    PROJECT_DIRECTOR = "project_director"
    PRODUCT_SUPERVISOR = "product_supervisor"
    CTO_SUPERVISOR = "cto_supervisor"
    REVIEW_SUPERVISOR = "review_supervisor"
    MARKETING_SUPERVISOR = "marketing_supervisor"
    CONTROL_PLANE = "control_plane"


class ToolCallStatus(str, Enum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    DENIED = "denied"


class GraphCheckpointStatus(str, Enum):
    ENTERED = "entered"
    COMPLETED = "completed"
    FAILED = "failed"


class Run(Base):
    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    title: Mapped[str] = mapped_column(Text)
    initial_prompt: Mapped[str] = mapped_column(Text)
    mode: Mapped[str] = mapped_column(Text, default="goal_control_plane")
    status: Mapped[RunStatus] = mapped_column(enum_type(RunStatus))
    global_goal: Mapped[str] = mapped_column(Text)
    config: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    budget_tokens: Mapped[int | None] = mapped_column(nullable=True)
    budget_cost: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    budget_time_seconds: Mapped[int | None] = mapped_column(nullable=True)
    final_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    stop_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    goals: Mapped[list["Goal"]] = relationship(back_populates="run")
    events: Mapped[list["Event"]] = relationship(back_populates="run")
    context_packs: Mapped[list["ContextPack"]] = relationship(back_populates="run")
    model_calls: Mapped[list["ModelCall"]] = relationship(back_populates="run")
    metrics_snapshots: Mapped[list["MetricsSnapshot"]] = relationship(back_populates="run")
    sandbox_sessions: Mapped[list["SandboxSession"]] = relationship(back_populates="run")
    sandbox_artifacts: Mapped[list["SandboxArtifact"]] = relationship(back_populates="run")
    capability_grants: Mapped[list["CapabilityGrant"]] = relationship(back_populates="run")
    repo_tasks: Mapped[list["RepoTask"]] = relationship(back_populates="run")
    knowledge_atoms: Mapped[list["KnowledgeAtom"]] = relationship(back_populates="run")
    second_brain_updates: Mapped[list["SecondBrainUpdate"]] = relationship(back_populates="run")
    second_brain_notes: Mapped[list["SecondBrainNote"]] = relationship(back_populates="run")
    second_brain_links: Mapped[list["SecondBrainLink"]] = relationship(back_populates="run")
    state_digests: Mapped[list["StateDigest"]] = relationship(back_populates="run")
    agent_sessions: Mapped[list["AgentSession"]] = relationship(back_populates="run")
    triggers: Mapped[list["Trigger"]] = relationship(back_populates="run")
    workflow_actions: Mapped[list["WorkflowAction"]] = relationship(back_populates="run")
    work_sessions: Mapped[list["WorkSession"]] = relationship(back_populates="run")
    decisions: Mapped[list["Decision"]] = relationship(back_populates="run")
    artifacts: Mapped[list["Artifact"]] = relationship(back_populates="run")
    role_snapshots: Mapped[list["RoleSnapshot"]] = relationship(back_populates="run")
    tool_calls: Mapped[list["ToolCall"]] = relationship(back_populates="run")
    graph_checkpoints: Mapped[list["GraphCheckpoint"]] = relationship(back_populates="run")
    discussions: Mapped[list["Discussion"]] = relationship(back_populates="run")


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    slug: Mapped[str] = mapped_column(Text, unique=True)
    label: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(default=True)
    config: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    sessions: Mapped[list["AgentSession"]] = relationship(back_populates="agent")
    owned_goals: Mapped[list["Goal"]] = relationship(back_populates="owner_agent")
    context_packs: Mapped[list["ContextPack"]] = relationship(back_populates="agent")
    atoms: Mapped[list["KnowledgeAtom"]] = relationship(back_populates="created_by_agent")
    owned_work_sessions: Mapped[list["WorkSession"]] = relationship(back_populates="owner_agent")
    owned_decisions: Mapped[list["Decision"]] = relationship(back_populates="owner_agent")
    owned_artifacts: Mapped[list["Artifact"]] = relationship(back_populates="owner_agent")
    created_artifact_versions: Mapped[list["ArtifactVersion"]] = relationship(back_populates="created_by_agent")


class AgentSession(Base):
    __tablename__ = "agent_sessions"
    __table_args__ = (
        Index("ix_agent_sessions_run_id_agent_id_created_at", "run_id", "agent_id", "created_at"),
        Index("ix_agent_sessions_work_session_id", "work_session_id"),
        Index("ix_agent_sessions_workflow_action_id", "workflow_action_id"),
        Index("ix_agent_sessions_output_contract", "output_contract"),
        Index("ix_agent_sessions_validation_status", "validation_status"),
        Index("ix_agent_sessions_review_kind_quality_signal", "review_kind", "quality_signal"),
        Index("ix_agent_sessions_dedupe_key", "dedupe_key"),
        Index("ix_agent_sessions_run_id_artifact_key", "run_id", "artifact_key"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    agent_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("agents.id"))
    work_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("work_sessions.id", ondelete="SET NULL"), nullable=True
    )
    workflow_action_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("workflow_actions.id", ondelete="SET NULL"), nullable=True
    )
    context_pack_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("context_packs.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[AgentSessionStatus] = mapped_column(enum_type(AgentSessionStatus))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_contract: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_kind: Mapped[str | None] = mapped_column(Text, nullable=True)
    quality_signal: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_artifact_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("artifacts.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_artifact_version_id: Mapped[str | None] = mapped_column(
        UUIDColumn,
        ForeignKey("artifact_versions.id", ondelete="SET NULL", use_alter=True),
        nullable=True,
    )
    source_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    dedupe_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    artifact_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_refs: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON_VARIANT, nullable=True)
    output_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    validation_status: Mapped[ValidationStatus | None] = mapped_column(
        enum_type(ValidationStatus), nullable=True
    )
    validation_errors: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON_VARIANT, nullable=True)
    repair_attempts: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    run: Mapped[Run] = relationship(back_populates="agent_sessions")
    agent: Mapped[Agent] = relationship(back_populates="sessions")
    work_session: Mapped["WorkSession | None"] = relationship(back_populates="agent_sessions")
    workflow_action: Mapped["WorkflowAction | None"] = relationship(back_populates="agent_sessions")
    context_pack: Mapped["ContextPack | None"] = relationship(back_populates="agent_sessions")
    model_calls: Mapped[list["ModelCall"]] = relationship(back_populates="agent_session")
    sandboxes: Mapped[list["SandboxSession"]] = relationship(back_populates="agent_session")
    repo_tasks: Mapped[list["RepoTask"]] = relationship(back_populates="agent_session")
    grants: Mapped[list["CapabilityGrant"]] = relationship(back_populates="agent_session")
    tool_calls: Mapped[list["ToolCall"]] = relationship(back_populates="agent_session")
    proposed_decisions: Mapped[list["Decision"]] = relationship(
        back_populates="source_agent_session",
        foreign_keys=lambda: [Decision.source_agent_session_id],
    )
    arbitrated_decisions: Mapped[list["Decision"]] = relationship(
        back_populates="source_arbitration_agent_session",
        foreign_keys=lambda: [Decision.source_arbitration_agent_session_id],
    )
    reviewed_artifact: Mapped["Artifact | None"] = relationship(
        back_populates="review_sessions",
        foreign_keys=lambda: [AgentSession.reviewed_artifact_id],
    )
    reviewed_artifact_version: Mapped["ArtifactVersion | None"] = relationship(
        back_populates="review_sessions",
        foreign_keys=lambda: [AgentSession.reviewed_artifact_version_id],
    )
    source_artifact_versions: Mapped[list["ArtifactVersion"]] = relationship(
        back_populates="source_agent_session",
        foreign_keys=lambda: [ArtifactVersion.source_agent_session_id],
    )


class Goal(Base):
    __tablename__ = "goals"
    __table_args__ = (
        Index("ix_goals_run_id_status_created_at", "run_id", "status", "created_at"),
        Index("ix_goals_parent_goal_id", "parent_goal_id"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    parent_goal_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("goals.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[GoalStatus] = mapped_column(enum_type(GoalStatus))
    priority: Mapped[GoalPriority] = mapped_column(enum_type(GoalPriority))
    owner_agent_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )
    participants: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    validation_criteria: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    blockers: Mapped[list[dict[str, Any]]] = mapped_column(JSON_VARIANT, default=list)
    created_by: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[Run] = relationship(back_populates="goals")
    parent_goal: Mapped["Goal | None"] = relationship(
        remote_side=lambda: [Goal.id],
        back_populates="child_goals",
    )
    child_goals: Mapped[list["Goal"]] = relationship(back_populates="parent_goal")
    owner_agent: Mapped["Agent | None"] = relationship(back_populates="owned_goals")
    status_history: Mapped[list["GoalStatusHistory"]] = relationship(back_populates="goal")
    context_packs: Mapped[list["ContextPack"]] = relationship(back_populates="goal")
    work_sessions: Mapped[list["WorkSession"]] = relationship(back_populates="goal")
    decisions: Mapped[list["Decision"]] = relationship(back_populates="goal")
    artifacts: Mapped[list["Artifact"]] = relationship(back_populates="goal")
    discussions: Mapped[list["Discussion"]] = relationship(back_populates="goal")
    sandbox_sessions: Mapped[list["SandboxSession"]] = relationship(back_populates="goal")


class GoalStatusHistory(Base):
    __tablename__ = "goal_status_history"
    __table_args__ = (Index("ix_goal_status_history_goal_id_created_at", "goal_id", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    goal_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("goals.id", ondelete="CASCADE"))
    previous_status: Mapped[GoalStatus | None] = mapped_column(enum_type(GoalStatus), nullable=True)
    new_status: Mapped[GoalStatus] = mapped_column(enum_type(GoalStatus))
    reason: Mapped[str] = mapped_column(Text)
    changed_by: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    goal: Mapped[Goal] = relationship(back_populates="status_history")


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_run_id_created_at", "run_id", "created_at"),
        Index("ix_events_run_type_created_at", "run_id", "event_type", "created_at"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    source_type: Mapped[str] = mapped_column(Text)
    source_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_type: Mapped[EventType] = mapped_column(enum_type(EventType))
    summary: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="events")
    trigger_sources: Mapped[list["Trigger"]] = relationship(back_populates="source_event")


class ContextPack(Base):
    __tablename__ = "context_packs"
    __table_args__ = (Index("ix_context_packs_run_id_created_at", "run_id", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    agent_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )
    goal_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("goals.id", ondelete="CASCADE"))
    context_type: Mapped[ContextPackType] = mapped_column(enum_type(ContextPackType))
    input_sources: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    content: Mapped[str] = mapped_column(Text)
    token_estimate: Mapped[int] = mapped_column(default=0)
    created_by: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="context_packs")
    agent: Mapped[Agent | None] = relationship(back_populates="context_packs")
    goal: Mapped[Goal] = relationship(back_populates="context_packs")
    input_to_work_sessions: Mapped[list["WorkSession"]] = relationship(back_populates="input_context_pack")
    agent_sessions: Mapped[list[AgentSession]] = relationship(back_populates="context_pack")
    source_artifact_versions: Mapped[list["ArtifactVersion"]] = relationship(back_populates="source_context_pack")


class ModelCall(Base):
    __tablename__ = "model_calls"
    __table_args__ = (Index("ix_model_calls_run_id_created_at", "run_id", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    agent_session_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("agent_sessions.id", ondelete="CASCADE"))
    provider: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(Text)
    input_tokens: Mapped[int | None] = mapped_column(nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(nullable=True)
    cost_estimate: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(nullable=True)
    params: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    status: Mapped[ModelCallStatus] = mapped_column(enum_type(ModelCallStatus))
    response_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="model_calls")
    agent_session: Mapped[AgentSession] = relationship(back_populates="model_calls")
    source_artifact_versions: Mapped[list["ArtifactVersion"]] = relationship(back_populates="source_model_call")


class MetricsSnapshot(Base):
    __tablename__ = "metrics_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "scope_type",
            "scope_id",
            "source_hash",
            "contract_version",
            name="uq_metrics_snapshots_logical",
        ),
        Index("ix_metrics_snapshots_run_id_created_at", "run_id", "created_at"),
        Index("ix_metrics_snapshots_run_scope", "run_id", "scope_type", "scope_id"),
        Index("ix_metrics_snapshots_run_scope_current", "run_id", "scope_type", "is_current"),
        Index("ix_metrics_snapshots_dedupe_key", "dedupe_key"),
        Index("ix_metrics_snapshots_source_hash", "source_hash"),
        Index(
            "uq_metrics_snapshots_current",
            "run_id",
            "scope_type",
            "scope_id",
            "contract_version",
            unique=True,
            postgresql_where=text("is_current IS TRUE"),
            sqlite_where=text("is_current IS 1"),
        ),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    scope_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    scope_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    tokens_in: Mapped[int] = mapped_column(default=0)
    tokens_out: Mapped[int] = mapped_column(default=0)
    cost_estimate: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    metrics: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    dedupe_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    contract_version: Mapped[str | None] = mapped_column(Text, nullable=True)
    supersedes_snapshot_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("metrics_snapshots.id", ondelete="SET NULL"), nullable=True
    )
    is_current: Mapped[bool | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="metrics_snapshots")
    supersedes_snapshot: Mapped["MetricsSnapshot | None"] = relationship(
        remote_side=lambda: [MetricsSnapshot.id],
        back_populates="superseded_by",
    )
    superseded_by: Mapped[list["MetricsSnapshot"]] = relationship(back_populates="supersedes_snapshot")


class SandboxSession(Base):
    __tablename__ = "sandbox_sessions"
    __table_args__ = (
        Index("ix_sandbox_sessions_run_id_status_started_at", "run_id", "status", "started_at"),
        Index("ix_sandbox_sessions_workflow_action_id", "workflow_action_id"),
        Index("ix_sandbox_sessions_goal_id", "goal_id"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    workflow_action_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("workflow_actions.id", ondelete="SET NULL"), nullable=True
    )
    goal_id: Mapped[str | None] = mapped_column(UUIDColumn, ForeignKey("goals.id", ondelete="SET NULL"), nullable=True)
    agent_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agent_sessions.id", ondelete="SET NULL"), nullable=True
    )
    provider: Mapped[str] = mapped_column(Text)
    status: Mapped[SandboxSessionStatus] = mapped_column(enum_type(SandboxSessionStatus))
    capabilities: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    workspace_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    artifacts_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    snapshot_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    status_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    config: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[Run] = relationship(back_populates="sandbox_sessions")
    workflow_action: Mapped["WorkflowAction | None"] = relationship(back_populates="sandbox_sessions")
    goal: Mapped[Goal | None] = relationship(back_populates="sandbox_sessions")
    agent_session: Mapped[AgentSession | None] = relationship(back_populates="sandboxes")
    commands: Mapped[list["SandboxCommand"]] = relationship(back_populates="sandbox_session")
    artifacts: Mapped[list["SandboxArtifact"]] = relationship(back_populates="sandbox_session")
    tool_calls: Mapped[list["ToolCall"]] = relationship(back_populates="sandbox_session")


class SandboxCommand(Base):
    __tablename__ = "sandbox_commands"
    __table_args__ = (
        Index("ix_sandbox_commands_sandbox_session_id_created_at", "sandbox_session_id", "created_at"),
        Index("ix_sandbox_commands_tool_call_id", "tool_call_id"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    sandbox_session_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("sandbox_sessions.id", ondelete="CASCADE"))
    tool_call_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("tool_calls.id", ondelete="SET NULL"), nullable=True
    )
    command: Mapped[str] = mapped_column(Text)
    cwd: Mapped[str | None] = mapped_column(Text, nullable=True)
    timeout_ms: Mapped[int | None] = mapped_column(nullable=True)
    env_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    status: Mapped[SandboxCommandStatus] = mapped_column(enum_type(SandboxCommandStatus))
    exit_code: Mapped[int | None] = mapped_column(nullable=True)
    stdout_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    stderr_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    files_changed: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    artifacts_created: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    duration_ms: Mapped[int | None] = mapped_column(nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    sandbox_session: Mapped[SandboxSession] = relationship(back_populates="commands")
    tool_call: Mapped["ToolCall | None"] = relationship(back_populates="sandbox_commands")
    artifacts: Mapped[list["SandboxArtifact"]] = relationship(back_populates="sandbox_command")


class CapabilityGrant(Base):
    __tablename__ = "capability_grants"
    __table_args__ = (
        Index("ix_capability_grants_run_id_status_created_at", "run_id", "status", "created_at"),
        Index("ix_capability_grants_workflow_action_id", "workflow_action_id"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    agent_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agent_sessions.id", ondelete="SET NULL"), nullable=True
    )
    workflow_action_id: Mapped[str | None] = mapped_column(UUIDColumn, nullable=True)
    requested_capabilities: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    granted_capabilities: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    denied_capabilities: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    preset: Mapped[str | None] = mapped_column(Text, nullable=True)
    policy_version: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[CapabilityGrantStatus] = mapped_column(enum_type(CapabilityGrantStatus))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="capability_grants")
    agent_session: Mapped[AgentSession | None] = relationship(back_populates="grants")
    tool_calls: Mapped[list["ToolCall"]] = relationship(back_populates="capability_grant")


class RepoTask(Base):
    __tablename__ = "repo_tasks"
    __table_args__ = (
        Index("ix_repo_tasks_run_id_status_created_at", "run_id", "status", "created_at"),
        Index("ix_repo_tasks_workflow_action_id", "workflow_action_id"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    workflow_action_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("workflow_actions.id", ondelete="SET NULL"), nullable=True
    )
    agent_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agent_sessions.id", ondelete="SET NULL"), nullable=True
    )
    target_type: Mapped[str] = mapped_column(Text)
    target_ref: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    input_payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    report_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    files_inspected: Mapped[list[dict[str, Any]]] = mapped_column(JSON_VARIANT, default=list)
    diff_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    github_pr_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="repo_tasks")
    workflow_action: Mapped["WorkflowAction | None"] = relationship(back_populates="repo_tasks")
    agent_session: Mapped[AgentSession | None] = relationship(back_populates="repo_tasks")


class SandboxArtifact(Base):
    __tablename__ = "sandbox_artifacts"
    __table_args__ = (
        Index("ix_sandbox_artifacts_run_id_created_at", "run_id", "created_at"),
        Index("ix_sandbox_artifacts_sandbox_session_id", "sandbox_session_id"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    sandbox_session_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("sandbox_sessions.id", ondelete="CASCADE"))
    sandbox_command_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("sandbox_commands.id", ondelete="SET NULL"), nullable=True
    )
    artifact_type: Mapped[str] = mapped_column(Text)
    relative_path: Mapped[str] = mapped_column(Text)
    size_bytes: Mapped[int] = mapped_column()
    content_hash: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="sandbox_artifacts")
    sandbox_session: Mapped[SandboxSession] = relationship(back_populates="artifacts")
    sandbox_command: Mapped[SandboxCommand | None] = relationship(back_populates="artifacts")


class KnowledgeAtom(Base):
    __tablename__ = "knowledge_atoms"
    __table_args__ = (
        Index("ix_knowledge_atoms_run_id_atom_type_status_created_at", "run_id", "atom_type", "status", "created_at"),
        Index("ix_knowledge_atoms_run_id_dedupe_key", "run_id", "dedupe_key"),
        Index("ix_knowledge_atoms_source_hash", "source_hash"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    source_type: Mapped[str] = mapped_column(Text)
    source_id: Mapped[str] = mapped_column(Text)
    atom_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    atom_type: Mapped[KnowledgeAtomType] = mapped_column(enum_type(KnowledgeAtomType))
    title: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    status: Mapped[KnowledgeAtomStatus] = mapped_column(enum_type(KnowledgeAtomStatus))
    tags: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    dedupe_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    note_id: Mapped[str | None] = mapped_column(UUIDColumn, nullable=True)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3), nullable=True)
    linked_goals: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON_VARIANT, nullable=True)
    linked_artifacts: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON_VARIANT, nullable=True)
    linked_decisions: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON_VARIANT, nullable=True)
    source_refs: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON_VARIANT, nullable=True)
    contract_version: Mapped[str] = mapped_column(Text, default="phase07.v1")
    created_by_agent_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="knowledge_atoms")
    created_by_agent: Mapped[Agent | None] = relationship(back_populates="atoms")


class SecondBrainUpdate(Base):
    __tablename__ = "second_brain_updates"
    __table_args__ = (
        UniqueConstraint("run_id", "update_kind", "dedupe_key", name="uq_second_brain_updates_logical"),
        Index("ix_second_brain_updates_workflow_action_id", "workflow_action_id"),
        Index("ix_second_brain_updates_trigger_id", "trigger_id"),
        Index("ix_second_brain_updates_context_pack_id", "context_pack_id"),
        Index("ix_second_brain_updates_run_id_status_created_at", "run_id", "status", "created_at"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    workflow_action_id: Mapped[str | None] = mapped_column(UUIDColumn, nullable=True)
    trigger_id: Mapped[str | None] = mapped_column(UUIDColumn, nullable=True)
    context_pack_id: Mapped[str | None] = mapped_column(UUIDColumn, nullable=True)
    status: Mapped[SecondBrainUpdateStatus] = mapped_column(enum_type(SecondBrainUpdateStatus))
    update_kind: Mapped[str] = mapped_column(Text, default="update")
    dedupe_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    input_atoms: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    ras_result: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    dedupe_report: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    write_report: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    created_notes: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    updated_notes: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    created_links: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    updated_mocs: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    skipped_duplicates: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    warnings: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="second_brain_updates")


class SecondBrainNote(Base):
    __tablename__ = "second_brain_notes"
    __table_args__ = (
        UniqueConstraint("note_key", name="uq_second_brain_notes_note_key"),
        Index("ix_second_brain_notes_run_id_type_status_created_at", "run_id", "note_type", "status", "created_at"),
        Index("ix_second_brain_notes_content_hash", "content_hash"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    note_key: Mapped[str] = mapped_column(Text)
    note_type: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    write_status: Mapped[str] = mapped_column(Text, default="indexed")
    title: Mapped[str] = mapped_column(Text)
    file_path: Mapped[str] = mapped_column(Text)
    frontmatter: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    content_markdown: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    tags: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    source_atom_ids: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    source_refs: Mapped[list[dict[str, Any]]] = mapped_column(JSON_VARIANT, default=list)
    linked_moc_keys: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    content_hash: Mapped[str] = mapped_column(Text)
    last_indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recovery_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    run: Mapped[Run] = relationship(back_populates="second_brain_notes")
    outgoing_links: Mapped[list["SecondBrainLink"]] = relationship(
        back_populates="source_note",
        foreign_keys=lambda: [SecondBrainLink.source_note_id],
    )
    incoming_links: Mapped[list["SecondBrainLink"]] = relationship(
        back_populates="target_note",
        foreign_keys=lambda: [SecondBrainLink.target_note_id],
    )


class SecondBrainLink(Base):
    __tablename__ = "second_brain_links"
    __table_args__ = (
        UniqueConstraint("source_note_id", "target_note_key", "link_type", name="uq_second_brain_links_logical"),
        Index("ix_second_brain_links_run_id_link_type_created_at", "run_id", "link_type", "created_at"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    source_note_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("second_brain_notes.id", ondelete="CASCADE"))
    target_note_id: Mapped[str | None] = mapped_column(
        UUIDColumn,
        ForeignKey("second_brain_notes.id", ondelete="SET NULL"),
        nullable=True,
    )
    target_note_key: Mapped[str] = mapped_column(Text)
    link_type: Mapped[str] = mapped_column(Text)
    source_refs: Mapped[list[dict[str, Any]]] = mapped_column(JSON_VARIANT, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="second_brain_links")
    source_note: Mapped[SecondBrainNote] = relationship(
        back_populates="outgoing_links",
        foreign_keys=lambda: [SecondBrainLink.source_note_id],
    )
    target_note: Mapped[SecondBrainNote | None] = relationship(
        back_populates="incoming_links",
        foreign_keys=lambda: [SecondBrainLink.target_note_id],
    )


class StateDigest(Base):
    __tablename__ = "state_digests"
    __table_args__ = (
        Index("ix_state_digests_run_id_digest_type_created_at", "run_id", "digest_type", "created_at"),
        Index("ix_state_digests_run_id_is_current_created_at", "run_id", "is_current", "created_at"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    workflow_action_id: Mapped[str | None] = mapped_column(UUIDColumn, nullable=True)
    trigger_id: Mapped[str | None] = mapped_column(UUIDColumn, nullable=True)
    goal_id: Mapped[str | None] = mapped_column(UUIDColumn, nullable=True)
    digest_type: Mapped[str] = mapped_column(Text, default="run_state")
    summary: Mapped[str] = mapped_column(Text)
    content: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    source_refs: Mapped[list[dict[str, Any]]] = mapped_column(JSON_VARIANT, default=list)
    source_hash: Mapped[str] = mapped_column(Text)
    contract_version: Mapped[str] = mapped_column(Text, default="phase07.v1")
    is_current: Mapped[bool] = mapped_column(default=True)
    supersedes_digest_id: Mapped[str | None] = mapped_column(UUIDColumn, nullable=True)
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="state_digests")


class Trigger(Base):
    __tablename__ = "triggers"
    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "trigger_type",
            "source_type",
            "source_id",
            "dedupe_key",
            name="uq_triggers_logical_dedupe",
        ),
        Index("ix_triggers_run_id_status_created_at", "run_id", "status", "created_at"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    source_event_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("events.id", ondelete="SET NULL"), nullable=True
    )
    trigger_type: Mapped[TriggerType] = mapped_column(enum_type(TriggerType))
    source_type: Mapped[str] = mapped_column(Text)
    source_id: Mapped[str] = mapped_column(Text)
    dedupe_key: Mapped[str] = mapped_column(Text)
    status: Mapped[TriggerStatus] = mapped_column(enum_type(TriggerStatus))
    reason: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[Run] = relationship(back_populates="triggers")
    source_event: Mapped[Event | None] = relationship(back_populates="trigger_sources")
    actions: Mapped[list["WorkflowAction"]] = relationship(back_populates="trigger")
    discussions: Mapped[list["Discussion"]] = relationship(back_populates="trigger")


class WorkflowAction(Base):
    __tablename__ = "workflow_actions"
    __table_args__ = (
        UniqueConstraint("trigger_id", "action_type", "dedupe_key", name="uq_workflow_actions_trigger_action"),
        Index("ix_workflow_actions_run_id_status_created_at", "run_id", "status", "created_at"),
        Index("ix_workflow_actions_run_type_status_created_at", "run_id", "action_type", "status", "created_at"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    trigger_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("triggers.id", ondelete="SET NULL"), nullable=True
    )
    dedupe_key: Mapped[str] = mapped_column(Text)
    action_type: Mapped[WorkflowActionType] = mapped_column(enum_type(WorkflowActionType))
    requested_by: Mapped[str] = mapped_column(Text)
    assigned_to: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[WorkflowActionStatus] = mapped_column(enum_type(WorkflowActionStatus))
    reason: Mapped[str] = mapped_column(Text)
    input_payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    output_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="workflow_actions")
    trigger: Mapped[Trigger | None] = relationship(back_populates="actions")
    agent_sessions: Mapped[list["AgentSession"]] = relationship(back_populates="workflow_action")
    artifacts: Mapped[list["Artifact"]] = relationship(back_populates="workflow_action")
    work_sessions: Mapped[list["WorkSession"]] = relationship(back_populates="workflow_action")
    decisions: Mapped[list["Decision"]] = relationship(back_populates="workflow_action")
    sandbox_sessions: Mapped[list["SandboxSession"]] = relationship(back_populates="workflow_action")
    repo_tasks: Mapped[list["RepoTask"]] = relationship(back_populates="workflow_action")
    tool_calls: Mapped[list["ToolCall"]] = relationship(back_populates="workflow_action")
    source_artifact_versions: Mapped[list["ArtifactVersion"]] = relationship(back_populates="source_workflow_action")
    discussions: Mapped[list["Discussion"]] = relationship(back_populates="workflow_action")


class WorkSession(Base):
    __tablename__ = "work_sessions"
    __table_args__ = (
        UniqueConstraint("workflow_action_id", "session_type", name="uq_work_sessions_action_session_type"),
        Index("ix_work_sessions_run_id_status_created_at", "run_id", "status", "created_at"),
        Index("ix_work_sessions_run_id_domain_session_type", "run_id", "domain", "session_type"),
        Index(
            "ix_work_sessions_workflow_action_id_session_type_dedupe_key",
            "workflow_action_id",
            "session_type",
            "dedupe_key",
        ),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    workflow_action_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("workflow_actions.id", ondelete="SET NULL"), nullable=True
    )
    owner_agent_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("agents.id"))
    goal_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("goals.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(Text)
    status: Mapped[WorkSessionStatus] = mapped_column(enum_type(WorkSessionStatus))
    session_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[str | None] = mapped_column(Text, nullable=True)
    input_context_pack_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("context_packs.id", ondelete="SET NULL"), nullable=True
    )
    summary: Mapped[str] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rollup_report: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    source_refs: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON_VARIANT, nullable=True)
    dedupe_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="work_sessions")
    workflow_action: Mapped[WorkflowAction | None] = relationship(back_populates="work_sessions")
    owner_agent: Mapped[Agent] = relationship(back_populates="owned_work_sessions")
    goal: Mapped[Goal] = relationship(back_populates="work_sessions")
    input_context_pack: Mapped[ContextPack | None] = relationship(back_populates="input_to_work_sessions")
    agent_sessions: Mapped[list[AgentSession]] = relationship(back_populates="work_session")
    proposed_decisions: Mapped[list["Decision"]] = relationship(back_populates="source_work_session")
    source_artifact_versions: Mapped[list["ArtifactVersion"]] = relationship(back_populates="source_work_session")


class Decision(Base):
    __tablename__ = "decisions"
    __table_args__ = (
        Index("ix_decisions_run_id_status_created_at", "run_id", "status", "created_at"),
        Index("ix_decisions_source_agent_session_id", "source_agent_session_id"),
        Index("ix_decisions_source_work_session_id", "source_work_session_id"),
        Index("ix_decisions_source_arbitration_agent_session_id", "source_arbitration_agent_session_id"),
        Index("ix_decisions_source_discussion_id", "source_discussion_id"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    workflow_action_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("workflow_actions.id", ondelete="SET NULL"), nullable=True
    )
    goal_id: Mapped[str | None] = mapped_column(UUIDColumn, ForeignKey("goals.id", ondelete="SET NULL"), nullable=True)
    source_agent_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agent_sessions.id", ondelete="SET NULL"), nullable=True
    )
    source_work_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("work_sessions.id", ondelete="SET NULL"), nullable=True
    )
    source_arbitration_agent_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agent_sessions.id", ondelete="SET NULL"), nullable=True
    )
    source_discussion_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("discussions.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[DecisionStatus] = mapped_column(enum_type(DecisionStatus))
    decision_type: Mapped[DecisionType] = mapped_column(enum_type(DecisionType))
    owner_agent_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("agents.id"))
    rationale: Mapped[str] = mapped_column(Text)
    alternatives_considered: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    arbitration_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    impacted_artifacts: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON_VARIANT, nullable=True)
    impacted_goals: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON_VARIANT, nullable=True)
    supersedes_decision_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("decisions.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[Run] = relationship(back_populates="decisions")
    workflow_action: Mapped[WorkflowAction | None] = relationship(back_populates="decisions")
    goal: Mapped[Goal | None] = relationship(back_populates="decisions")
    source_agent_session: Mapped[AgentSession | None] = relationship(
        back_populates="proposed_decisions",
        foreign_keys=lambda: [Decision.source_agent_session_id],
    )
    source_work_session: Mapped[WorkSession | None] = relationship(back_populates="proposed_decisions")
    source_arbitration_agent_session: Mapped[AgentSession | None] = relationship(
        back_populates="arbitrated_decisions",
        foreign_keys=lambda: [Decision.source_arbitration_agent_session_id],
    )
    source_discussion: Mapped["Discussion | None"] = relationship(back_populates="decisions")
    owner_agent: Mapped[Agent] = relationship(back_populates="owned_decisions")
    supersedes_decision: Mapped["Decision | None"] = relationship(
        remote_side=lambda: [Decision.id],
        back_populates="superseded_by",
    )
    superseded_by: Mapped[list["Decision"]] = relationship(back_populates="supersedes_decision")


class RoleSnapshot(Base):
    __tablename__ = "role_snapshots"
    __table_args__ = (Index("ix_role_snapshots_run_id_role_created_at", "run_id", "role", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    role: Mapped[RoleSnapshotRole] = mapped_column(enum_type(RoleSnapshotRole))
    content: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    source_refs: Mapped[list[dict[str, Any]]] = mapped_column(JSON_VARIANT, default=list)
    source_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    contract_version: Mapped[str] = mapped_column(Text, default="phase07.v1")
    is_current: Mapped[bool] = mapped_column(default=True)
    token_estimate: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    supersedes_snapshot_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("role_snapshots.id", ondelete="SET NULL"), nullable=True
    )
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[Run] = relationship(back_populates="role_snapshots")
    supersedes_snapshot: Mapped["RoleSnapshot | None"] = relationship(
        remote_side=lambda: [RoleSnapshot.id],
        back_populates="superseded_by",
    )
    superseded_by: Mapped[list["RoleSnapshot"]] = relationship(back_populates="supersedes_snapshot")


class Artifact(Base):
    __tablename__ = "artifacts"
    __table_args__ = (
        UniqueConstraint("run_id", "artifact_key", name="uq_artifacts_run_key"),
        Index("ix_artifacts_run_id_artifact_type_status_created_at", "run_id", "artifact_type", "status", "created_at"),
        Index("ix_artifacts_run_key_status", "run_id", "artifact_key", "status"),
        Index("ix_artifacts_run_id_goal_id", "run_id", "goal_id"),
        Index("ix_artifacts_run_id_canonical_key", "run_id", "canonical_key"),
        Index("ix_artifacts_run_id_artifact_family", "run_id", "artifact_family"),
        Index("ix_artifacts_current_version_id", "current_version_id"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    goal_id: Mapped[str | None] = mapped_column(UUIDColumn, ForeignKey("goals.id", ondelete="SET NULL"), nullable=True)
    workflow_action_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("workflow_actions.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(Text)
    artifact_key: Mapped[str] = mapped_column(Text)
    artifact_type: Mapped[ArtifactType] = mapped_column(enum_type(ArtifactType))
    canonical_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    artifact_family: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ArtifactStatus] = mapped_column(enum_type(ArtifactStatus))
    owner_agent_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )
    current_version_id: Mapped[str | None] = mapped_column(
        UUIDColumn,
        ForeignKey("artifact_versions.id", ondelete="SET NULL", use_alter=True),
        nullable=True,
    )
    metadata_payload: Mapped[dict[str, Any]] = mapped_column("metadata", JSON_VARIANT, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    run: Mapped[Run] = relationship(back_populates="artifacts")
    goal: Mapped[Goal | None] = relationship(back_populates="artifacts")
    workflow_action: Mapped[WorkflowAction | None] = relationship(back_populates="artifacts")
    owner_agent: Mapped[Agent | None] = relationship(back_populates="owned_artifacts")
    current_version: Mapped["ArtifactVersion | None"] = relationship(
        back_populates="current_for_artifacts",
        foreign_keys=lambda: [Artifact.current_version_id],
        post_update=True,
    )
    review_sessions: Mapped[list["AgentSession"]] = relationship(
        back_populates="reviewed_artifact",
        foreign_keys=lambda: [AgentSession.reviewed_artifact_id],
    )
    versions: Mapped[list["ArtifactVersion"]] = relationship(
        back_populates="artifact",
        foreign_keys=lambda: [ArtifactVersion.artifact_id],
        order_by=lambda: ArtifactVersion.version_number.asc(),
    )


class ArtifactVersion(Base):
    __tablename__ = "artifact_versions"
    __table_args__ = (
        UniqueConstraint("artifact_id", "version_number", name="uq_artifact_versions_number"),
        UniqueConstraint("artifact_id", "dedupe_key", name="uq_artifact_versions_dedupe"),
        Index("ix_artifact_versions_artifact_id_content_hash", "artifact_id", "content_hash"),
        Index("ix_artifact_versions_artifact_id_source_hash_contract_version", "artifact_id", "source_hash", "contract_version"),
        Index("ix_artifact_versions_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    artifact_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("artifacts.id", ondelete="CASCADE"))
    version_number: Mapped[int] = mapped_column()
    title: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    content_format: Mapped[ArtifactContentFormat] = mapped_column(enum_type(ArtifactContentFormat))
    content_hash: Mapped[str] = mapped_column(Text)
    dedupe_key: Mapped[str] = mapped_column(Text)
    source_hash: Mapped[str] = mapped_column(Text)
    contract_version: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    source_refs: Mapped[list[dict[str, Any]]] = mapped_column(JSON_VARIANT, default=list)
    structured_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    validation_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    validation_status: Mapped[ValidationStatus | None] = mapped_column(enum_type(ValidationStatus), nullable=True)
    validation_errors: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON_VARIANT, nullable=True)
    readiness_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    gap_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    created_by_agent_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )
    source_workflow_action_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("workflow_actions.id", ondelete="SET NULL"), nullable=True
    )
    source_work_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("work_sessions.id", ondelete="SET NULL"), nullable=True
    )
    source_agent_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agent_sessions.id", ondelete="SET NULL"), nullable=True
    )
    source_context_pack_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("context_packs.id", ondelete="SET NULL"), nullable=True
    )
    source_model_call_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("model_calls.id", ondelete="SET NULL"), nullable=True
    )
    revised_from_version_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("artifact_versions.id", ondelete="SET NULL"), nullable=True
    )
    revision_request: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    revision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    artifact: Mapped[Artifact] = relationship(
        back_populates="versions",
        foreign_keys=lambda: [ArtifactVersion.artifact_id],
    )
    current_for_artifacts: Mapped[list[Artifact]] = relationship(
        back_populates="current_version",
        foreign_keys=lambda: [Artifact.current_version_id],
    )
    created_by_agent: Mapped[Agent | None] = relationship(back_populates="created_artifact_versions")
    source_workflow_action: Mapped[WorkflowAction | None] = relationship(back_populates="source_artifact_versions")
    source_work_session: Mapped[WorkSession | None] = relationship(back_populates="source_artifact_versions")
    source_agent_session: Mapped[AgentSession | None] = relationship(
        back_populates="source_artifact_versions",
        foreign_keys=lambda: [ArtifactVersion.source_agent_session_id],
    )
    source_context_pack: Mapped[ContextPack | None] = relationship(back_populates="source_artifact_versions")
    source_model_call: Mapped[ModelCall | None] = relationship(back_populates="source_artifact_versions")
    review_sessions: Mapped[list["AgentSession"]] = relationship(
        back_populates="reviewed_artifact_version",
        foreign_keys=lambda: [AgentSession.reviewed_artifact_version_id],
    )
    revised_from_version: Mapped["ArtifactVersion | None"] = relationship(
        remote_side=lambda: [ArtifactVersion.id],
        back_populates="revised_versions",
        foreign_keys=lambda: [ArtifactVersion.revised_from_version_id],
    )
    revised_versions: Mapped[list["ArtifactVersion"]] = relationship(
        back_populates="revised_from_version",
        foreign_keys=lambda: [ArtifactVersion.revised_from_version_id],
    )


class Discussion(Base):
    __tablename__ = "discussions"
    __table_args__ = (
        Index("ix_discussions_run_id_status_created_at", "run_id", "status", "created_at"),
        Index("ix_discussions_goal_id_created_at", "goal_id", "created_at"),
        Index("ix_discussions_workflow_action_id", "workflow_action_id"),
        Index("ix_discussions_dedupe_key", "dedupe_key"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    goal_id: Mapped[str | None] = mapped_column(UUIDColumn, ForeignKey("goals.id", ondelete="SET NULL"), nullable=True)
    trigger_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("triggers.id", ondelete="SET NULL"), nullable=True
    )
    workflow_action_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("workflow_actions.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(Text)
    objective: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, default="created")
    participants: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    budget_tokens: Mapped[int | None] = mapped_column(nullable=True)
    max_rounds: Mapped[int] = mapped_column(default=4)
    rounds_completed: Mapped[int] = mapped_column(default=0)
    summary: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    decision_output: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    source_refs: Mapped[list[dict[str, Any]]] = mapped_column(JSON_VARIANT, default=list)
    dedupe_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="discussions")
    goal: Mapped[Goal | None] = relationship(back_populates="discussions")
    trigger: Mapped[Trigger | None] = relationship(back_populates="discussions")
    workflow_action: Mapped[WorkflowAction | None] = relationship(back_populates="discussions")
    rounds: Mapped[list["DiscussionRound"]] = relationship(back_populates="discussion")
    decisions: Mapped[list["Decision"]] = relationship(back_populates="source_discussion")


class DiscussionRound(Base):
    __tablename__ = "discussion_rounds"
    __table_args__ = (
        UniqueConstraint("discussion_id", "round_number", name="uq_discussion_rounds_number"),
        Index("ix_discussion_rounds_discussion_id_created_at", "discussion_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    discussion_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("discussions.id", ondelete="CASCADE"))
    round_number: Mapped[int] = mapped_column()
    round_type: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, default="created")
    facilitator_role: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    messages: Mapped[list[dict[str, Any]]] = mapped_column(JSON_VARIANT, default=list)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_agent_session_ids: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    source_model_call_ids: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    source_refs: Mapped[list[dict[str, Any]]] = mapped_column(JSON_VARIANT, default=list)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    discussion: Mapped[Discussion] = relationship(back_populates="rounds")


class ToolCall(Base):
    __tablename__ = "tool_calls"
    __table_args__ = (
        Index("ix_tool_calls_run_id_status_created_at", "run_id", "status", "created_at"),
        Index("ix_tool_calls_workflow_action_id", "workflow_action_id"),
        Index("ix_tool_calls_capability_grant_id", "capability_grant_id"),
        Index("ix_tool_calls_sandbox_session_id", "sandbox_session_id"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    workflow_action_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("workflow_actions.id", ondelete="SET NULL"), nullable=True
    )
    agent_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agent_sessions.id", ondelete="SET NULL"), nullable=True
    )
    capability_grant_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("capability_grants.id", ondelete="SET NULL"), nullable=True
    )
    sandbox_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("sandbox_sessions.id", ondelete="SET NULL"), nullable=True
    )
    parent_tool_call_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("tool_calls.id", ondelete="SET NULL"), nullable=True
    )
    tool_name: Mapped[str] = mapped_column(Text)
    input_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    input_payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    output_summary: Mapped[str] = mapped_column(Text)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    status: Mapped[ToolCallStatus] = mapped_column(enum_type(ToolCallStatus))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="tool_calls")
    workflow_action: Mapped[WorkflowAction | None] = relationship(back_populates="tool_calls")
    agent_session: Mapped[AgentSession | None] = relationship(back_populates="tool_calls")
    capability_grant: Mapped[CapabilityGrant | None] = relationship(back_populates="tool_calls")
    sandbox_session: Mapped[SandboxSession | None] = relationship(back_populates="tool_calls")
    parent_tool_call: Mapped["ToolCall | None"] = relationship(
        remote_side=lambda: [ToolCall.id],
        back_populates="child_tool_calls",
    )
    child_tool_calls: Mapped[list["ToolCall"]] = relationship(back_populates="parent_tool_call")
    sandbox_commands: Mapped[list["SandboxCommand"]] = relationship(back_populates="tool_call")


class GraphCheckpoint(Base):
    __tablename__ = "graph_checkpoints"
    __table_args__ = (
        UniqueConstraint("run_id", "graph_name", "sequence_number", name="uq_graph_checkpoints_sequence"),
        Index("ix_graph_checkpoints_run_id_graph_name_created_at", "run_id", "graph_name", "created_at"),
        Index(
            "ix_graph_checkpoints_run_id_graph_name_status_created_at",
            "run_id",
            "graph_name",
            "checkpoint_status",
            "created_at",
        ),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    graph_name: Mapped[str] = mapped_column(Text)
    node_name: Mapped[str] = mapped_column(Text)
    resume_node_name: Mapped[str] = mapped_column(Text)
    sequence_number: Mapped[int] = mapped_column()
    checkpoint_status: Mapped[GraphCheckpointStatus] = mapped_column(enum_type(GraphCheckpointStatus))
    state_payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    error_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[Run] = relationship(back_populates="graph_checkpoints")


@event.listens_for(Event, "before_update", propagate=True)
def prevent_event_update(_: Any, __: Any, target: Event) -> None:
    raise RuntimeError(f"events is append-only; attempted update on {target.id}")


@event.listens_for(Event, "before_delete", propagate=True)
def prevent_event_delete(_: Any, __: Any, target: Event) -> None:
    raise RuntimeError(f"events is append-only; attempted delete on {target.id}")
