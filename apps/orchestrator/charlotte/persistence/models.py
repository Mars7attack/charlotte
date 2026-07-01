from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Index, Numeric, Text, UniqueConstraint, event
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
    SECOND_BRAIN_UPDATE_CREATED = "second_brain_update_created"
    SECOND_BRAIN_UPDATE_SKIPPED = "second_brain_update_skipped"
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
    TOOL_CALLED = "tool_called"
    CONTROL_LOOP_COMPLETED = "control_loop_completed"
    CONTROL_LOOP_PAUSED = "control_loop_paused"
    METRICS_SNAPSHOT_CREATED = "metrics_snapshot_created"
    RUN_COMPLETED = "run_completed"
    RUN_FAILED = "run_failed"


class ContextPackType(str, Enum):
    TASK = "task"
    CONTINUATION = "continuation"
    SUPERVISOR_REVIEW = "supervisor_review"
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
    REJECTED = "rejected"


class SecondBrainUpdateStatus(str, Enum):
    CREATED = "created"
    SKIPPED = "skipped"
    FAILED = "failed"


class TriggerType(str, Enum):
    GOAL_BLOCKED = "goal_blocked"
    GOAL_READY_FOR_REVIEW = "goal_ready_for_review"
    GOAL_NEEDS_ARBITRATION = "goal_needs_arbitration"
    DECISION_PROPOSED = "decision_proposed"
    ALL_REQUIRED_GOALS_VALIDATED = "all_required_goals_validated"


class TriggerStatus(str, Enum):
    OPEN = "open"
    RESOLVED = "resolved"
    IGNORED = "ignored"
    FAILED = "failed"


class WorkflowActionType(str, Enum):
    WORK_SESSION = "work_session"
    REVIEW_TASK = "review_task"
    DECISION_ARBITRATION = "decision_arbitration"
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
    CONTROL_PLANE = "control_plane"


class ToolCallStatus(str, Enum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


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
    capability_grants: Mapped[list["CapabilityGrant"]] = relationship(back_populates="run")
    knowledge_atoms: Mapped[list["KnowledgeAtom"]] = relationship(back_populates="run")
    second_brain_updates: Mapped[list["SecondBrainUpdate"]] = relationship(back_populates="run")
    agent_sessions: Mapped[list["AgentSession"]] = relationship(back_populates="run")
    triggers: Mapped[list["Trigger"]] = relationship(back_populates="run")
    workflow_actions: Mapped[list["WorkflowAction"]] = relationship(back_populates="run")
    work_sessions: Mapped[list["WorkSession"]] = relationship(back_populates="run")
    decisions: Mapped[list["Decision"]] = relationship(back_populates="run")
    role_snapshots: Mapped[list["RoleSnapshot"]] = relationship(back_populates="run")
    tool_calls: Mapped[list["ToolCall"]] = relationship(back_populates="run")
    graph_checkpoints: Mapped[list["GraphCheckpoint"]] = relationship(back_populates="run")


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


class AgentSession(Base):
    __tablename__ = "agent_sessions"
    __table_args__ = (
        Index("ix_agent_sessions_run_id_agent_id_created_at", "run_id", "agent_id", "created_at"),
        Index("ix_agent_sessions_work_session_id", "work_session_id"),
        Index("ix_agent_sessions_output_contract", "output_contract"),
        Index("ix_agent_sessions_validation_status", "validation_status"),
    )

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    agent_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("agents.id"))
    work_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("work_sessions.id", ondelete="SET NULL"), nullable=True
    )
    context_pack_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("context_packs.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[AgentSessionStatus] = mapped_column(enum_type(AgentSessionStatus))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_contract: Mapped[str | None] = mapped_column(Text, nullable=True)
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
    context_pack: Mapped["ContextPack | None"] = relationship(back_populates="agent_sessions")
    model_calls: Mapped[list["ModelCall"]] = relationship(back_populates="agent_session")
    sandboxes: Mapped[list["SandboxSession"]] = relationship(back_populates="agent_session")
    grants: Mapped[list["CapabilityGrant"]] = relationship(back_populates="agent_session")
    tool_calls: Mapped[list["ToolCall"]] = relationship(back_populates="agent_session")
    proposed_decisions: Mapped[list["Decision"]] = relationship(back_populates="source_agent_session")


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
    __table_args__ = (Index("ix_events_run_id_created_at", "run_id", "created_at"),)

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


class MetricsSnapshot(Base):
    __tablename__ = "metrics_snapshots"
    __table_args__ = (Index("ix_metrics_snapshots_run_id_created_at", "run_id", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    tokens_in: Mapped[int] = mapped_column(default=0)
    tokens_out: Mapped[int] = mapped_column(default=0)
    cost_estimate: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="metrics_snapshots")


class SandboxSession(Base):
    __tablename__ = "sandbox_sessions"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    agent_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agent_sessions.id", ondelete="SET NULL"), nullable=True
    )
    provider: Mapped[str] = mapped_column(Text)
    status: Mapped[SandboxSessionStatus] = mapped_column(enum_type(SandboxSessionStatus))
    capabilities: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    config: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[Run] = relationship(back_populates="sandbox_sessions")
    agent_session: Mapped[AgentSession | None] = relationship(back_populates="sandboxes")
    commands: Mapped[list["SandboxCommand"]] = relationship(back_populates="sandbox_session")


class SandboxCommand(Base):
    __tablename__ = "sandbox_commands"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    sandbox_session_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("sandbox_sessions.id", ondelete="CASCADE"))
    command: Mapped[str] = mapped_column(Text)
    status: Mapped[SandboxCommandStatus] = mapped_column(enum_type(SandboxCommandStatus))
    exit_code: Mapped[int | None] = mapped_column(nullable=True)
    stdout_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    stderr_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    files_changed: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    artifacts_created: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    duration_ms: Mapped[int | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    sandbox_session: Mapped[SandboxSession] = relationship(back_populates="commands")


class CapabilityGrant(Base):
    __tablename__ = "capability_grants"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    agent_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agent_sessions.id", ondelete="SET NULL"), nullable=True
    )
    workflow_action_id: Mapped[str | None] = mapped_column(UUIDColumn, nullable=True)
    requested_capabilities: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    granted_capabilities: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    denied_capabilities: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[CapabilityGrantStatus] = mapped_column(enum_type(CapabilityGrantStatus))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="capability_grants")
    agent_session: Mapped[AgentSession | None] = relationship(back_populates="grants")


class KnowledgeAtom(Base):
    __tablename__ = "knowledge_atoms"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    source_type: Mapped[str] = mapped_column(Text)
    source_id: Mapped[str] = mapped_column(Text)
    atom_type: Mapped[KnowledgeAtomType] = mapped_column(enum_type(KnowledgeAtomType))
    title: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    status: Mapped[KnowledgeAtomStatus] = mapped_column(enum_type(KnowledgeAtomStatus))
    tags: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    created_by_agent_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="knowledge_atoms")
    created_by_agent: Mapped[Agent | None] = relationship(back_populates="atoms")


class SecondBrainUpdate(Base):
    __tablename__ = "second_brain_updates"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    status: Mapped[SecondBrainUpdateStatus] = mapped_column(enum_type(SecondBrainUpdateStatus))
    input_atoms: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    created_notes: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    updated_notes: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    skipped_duplicates: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    warnings: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="second_brain_updates")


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


class WorkflowAction(Base):
    __tablename__ = "workflow_actions"
    __table_args__ = (
        UniqueConstraint("trigger_id", "action_type", "dedupe_key", name="uq_workflow_actions_trigger_action"),
        Index("ix_workflow_actions_run_id_status_created_at", "run_id", "status", "created_at"),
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
    work_sessions: Mapped[list["WorkSession"]] = relationship(back_populates="workflow_action")
    decisions: Mapped[list["Decision"]] = relationship(back_populates="workflow_action")
    tool_calls: Mapped[list["ToolCall"]] = relationship(back_populates="workflow_action")


class WorkSession(Base):
    __tablename__ = "work_sessions"
    __table_args__ = (
        UniqueConstraint("workflow_action_id", "session_type", name="uq_work_sessions_action_session_type"),
        Index("ix_work_sessions_run_id_status_created_at", "run_id", "status", "created_at"),
        Index("ix_work_sessions_run_id_domain_session_type", "run_id", "domain", "session_type"),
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
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="work_sessions")
    workflow_action: Mapped[WorkflowAction | None] = relationship(back_populates="work_sessions")
    owner_agent: Mapped[Agent] = relationship(back_populates="owned_work_sessions")
    goal: Mapped[Goal] = relationship(back_populates="work_sessions")
    input_context_pack: Mapped[ContextPack | None] = relationship(back_populates="input_to_work_sessions")
    agent_sessions: Mapped[list[AgentSession]] = relationship(back_populates="work_session")
    proposed_decisions: Mapped[list["Decision"]] = relationship(back_populates="source_work_session")


class Decision(Base):
    __tablename__ = "decisions"
    __table_args__ = (
        Index("ix_decisions_run_id_status_created_at", "run_id", "status", "created_at"),
        Index("ix_decisions_source_agent_session_id", "source_agent_session_id"),
        Index("ix_decisions_source_work_session_id", "source_work_session_id"),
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
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[DecisionStatus] = mapped_column(enum_type(DecisionStatus))
    decision_type: Mapped[DecisionType] = mapped_column(enum_type(DecisionType))
    owner_agent_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("agents.id"))
    rationale: Mapped[str] = mapped_column(Text)
    alternatives_considered: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    supersedes_decision_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("decisions.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[Run] = relationship(back_populates="decisions")
    workflow_action: Mapped[WorkflowAction | None] = relationship(back_populates="decisions")
    goal: Mapped[Goal | None] = relationship(back_populates="decisions")
    source_agent_session: Mapped[AgentSession | None] = relationship(back_populates="proposed_decisions")
    source_work_session: Mapped[WorkSession | None] = relationship(back_populates="proposed_decisions")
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
    token_estimate: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    supersedes_snapshot_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("role_snapshots.id", ondelete="SET NULL"), nullable=True
    )

    run: Mapped[Run] = relationship(back_populates="role_snapshots")
    supersedes_snapshot: Mapped["RoleSnapshot | None"] = relationship(
        remote_side=lambda: [RoleSnapshot.id],
        back_populates="superseded_by",
    )
    superseded_by: Mapped[list["RoleSnapshot"]] = relationship(back_populates="supersedes_snapshot")


class ToolCall(Base):
    __tablename__ = "tool_calls"
    __table_args__ = (Index("ix_tool_calls_run_id_status_created_at", "run_id", "status", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    workflow_action_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("workflow_actions.id", ondelete="SET NULL"), nullable=True
    )
    agent_session_id: Mapped[str | None] = mapped_column(
        UUIDColumn, ForeignKey("agent_sessions.id", ondelete="SET NULL"), nullable=True
    )
    tool_name: Mapped[str] = mapped_column(Text)
    input_payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    output_summary: Mapped[str] = mapped_column(Text)
    output_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    status: Mapped[ToolCallStatus] = mapped_column(enum_type(ToolCallStatus))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="tool_calls")
    workflow_action: Mapped[WorkflowAction | None] = relationship(back_populates="tool_calls")
    agent_session: Mapped[AgentSession | None] = relationship(back_populates="tool_calls")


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
