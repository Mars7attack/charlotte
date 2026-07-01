from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Numeric, String, Text, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, Uuid

from charlotte.persistence.db import Base


def now_utc() -> datetime:
    return datetime.now(UTC)


JSON_VARIANT = JSON().with_variant(JSONB(), "postgresql")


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


class GoalStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    VALIDATED = "validated"


class GoalPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EventType(str, Enum):
    RUN_CREATED = "run_created"
    GOAL_CREATED = "goal_created"
    RUN_STARTED = "run_started"
    GOAL_STATUS_CHANGED = "goal_status_changed"
    CONTEXT_PACK_CREATED = "context_pack_created"
    MODEL_ROUTED = "model_routed"
    AGENT_STARTED = "agent_started"
    MODEL_CALL_STARTED = "model_call_started"
    MODEL_CALL_COMPLETED = "model_call_completed"
    MODEL_CALL_FAILED = "model_call_failed"
    AGENT_COMPLETED = "agent_completed"
    SANDBOX_SESSION_STARTED = "sandbox_session_started"
    CAPABILITY_GRANT_CREATED = "capability_grant_created"
    SANDBOX_COMMAND_EXECUTED = "sandbox_command_executed"
    KNOWLEDGE_ATOM_CREATED = "knowledge_atom_created"
    SECOND_BRAIN_UPDATE_CREATED = "second_brain_update_created"
    SECOND_BRAIN_UPDATE_SKIPPED = "second_brain_update_skipped"
    METRICS_SNAPSHOT_CREATED = "metrics_snapshot_created"
    RUN_COMPLETED = "run_completed"
    RUN_FAILED = "run_failed"


class ContextPackType(str, Enum):
    TASK = "task"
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


UUIDColumn = Uuid(as_uuid=False)


class Run(Base):
    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    title: Mapped[str] = mapped_column(String(255))
    initial_prompt: Mapped[str] = mapped_column(Text)
    mode: Mapped[str] = mapped_column(String(64), default="lab")
    status: Mapped[RunStatus] = mapped_column(SAEnum(RunStatus, values_callable=lambda x: [i.value for i in x]))
    global_goal: Mapped[str] = mapped_column(Text)
    config: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    budget_tokens: Mapped[int | None] = mapped_column(nullable=True)
    budget_cost: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    budget_time_seconds: Mapped[int | None] = mapped_column(nullable=True)
    final_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    stop_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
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


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    slug: Mapped[str] = mapped_column(String(64), unique=True)
    label: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(64))
    is_active: Mapped[bool] = mapped_column(default=True)
    config: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    sessions: Mapped[list["AgentSession"]] = relationship(back_populates="agent")
    owned_goals: Mapped[list["Goal"]] = relationship(back_populates="owner_agent")
    context_packs: Mapped[list["ContextPack"]] = relationship(back_populates="agent")
    atoms: Mapped[list["KnowledgeAtom"]] = relationship(back_populates="created_by_agent")


class AgentSession(Base):
    __tablename__ = "agent_sessions"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    agent_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("agents.id"))
    status: Mapped[AgentSessionStatus] = mapped_column(
        SAEnum(AgentSessionStatus, values_callable=lambda x: [i.value for i in x])
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    run: Mapped[Run] = relationship(back_populates="agent_sessions")
    agent: Mapped[Agent] = relationship(back_populates="sessions")
    model_calls: Mapped[list["ModelCall"]] = relationship(back_populates="agent_session")
    sandboxes: Mapped[list["SandboxSession"]] = relationship(back_populates="agent_session")
    grants: Mapped[list["CapabilityGrant"]] = relationship(back_populates="agent_session")


class Goal(Base):
    __tablename__ = "goals"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    parent_goal_id: Mapped[str | None] = mapped_column(UUIDColumn, ForeignKey("goals.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[GoalStatus] = mapped_column(SAEnum(GoalStatus, values_callable=lambda x: [i.value for i in x]))
    priority: Mapped[GoalPriority] = mapped_column(
        SAEnum(GoalPriority, values_callable=lambda x: [i.value for i in x])
    )
    owner_agent_id: Mapped[str | None] = mapped_column(UUIDColumn, ForeignKey("agents.id"), nullable=True)
    participants: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    validation_criteria: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    blockers: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    created_by: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[Run] = relationship(back_populates="goals")
    parent_goal: Mapped["Goal | None"] = relationship(remote_side=[id], back_populates="child_goals")
    child_goals: Mapped[list["Goal"]] = relationship(back_populates="parent_goal")
    owner_agent: Mapped["Agent | None"] = relationship(back_populates="owned_goals")
    status_history: Mapped[list["GoalStatusHistory"]] = relationship(back_populates="goal")
    context_packs: Mapped[list["ContextPack"]] = relationship(back_populates="goal")


class GoalStatusHistory(Base):
    __tablename__ = "goal_status_history"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    goal_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("goals.id", ondelete="CASCADE"))
    previous_status: Mapped[GoalStatus | None] = mapped_column(
        SAEnum(GoalStatus, values_callable=lambda x: [i.value for i in x]), nullable=True
    )
    new_status: Mapped[GoalStatus] = mapped_column(SAEnum(GoalStatus, values_callable=lambda x: [i.value for i in x]))
    reason: Mapped[str] = mapped_column(Text)
    changed_by: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    goal: Mapped[Goal] = relationship(back_populates="status_history")


class Event(Base):
    __tablename__ = "events"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    source_type: Mapped[str] = mapped_column(String(64))
    source_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    event_type: Mapped[EventType] = mapped_column(SAEnum(EventType, values_callable=lambda x: [i.value for i in x]))
    summary: Mapped[str] = mapped_column(String(255))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="events")


class ContextPack(Base):
    __tablename__ = "context_packs"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    agent_id: Mapped[str | None] = mapped_column(UUIDColumn, ForeignKey("agents.id"), nullable=True)
    goal_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("goals.id", ondelete="CASCADE"))
    context_type: Mapped[ContextPackType] = mapped_column(
        SAEnum(ContextPackType, values_callable=lambda x: [i.value for i in x])
    )
    input_sources: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    content: Mapped[str] = mapped_column(Text)
    token_estimate: Mapped[int] = mapped_column(default=0)
    created_by: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="context_packs")
    agent: Mapped[Agent | None] = relationship(back_populates="context_packs")
    goal: Mapped[Goal] = relationship(back_populates="context_packs")


class ModelCall(Base):
    __tablename__ = "model_calls"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    agent_session_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("agent_sessions.id", ondelete="CASCADE"))
    provider: Mapped[str] = mapped_column(String(64))
    model: Mapped[str] = mapped_column(String(255))
    input_tokens: Mapped[int | None] = mapped_column(nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(nullable=True)
    cost_estimate: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(nullable=True)
    params: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    status: Mapped[ModelCallStatus] = mapped_column(
        SAEnum(ModelCallStatus, values_callable=lambda x: [i.value for i in x])
    )
    response_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="model_calls")
    agent_session: Mapped[AgentSession] = relationship(back_populates="model_calls")


class MetricsSnapshot(Base):
    __tablename__ = "metrics_snapshots"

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
    provider: Mapped[str] = mapped_column(String(64))
    status: Mapped[SandboxSessionStatus] = mapped_column(
        SAEnum(SandboxSessionStatus, values_callable=lambda x: [i.value for i in x])
    )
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
    status: Mapped[SandboxCommandStatus] = mapped_column(
        SAEnum(SandboxCommandStatus, values_callable=lambda x: [i.value for i in x])
    )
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
    status: Mapped[CapabilityGrantStatus] = mapped_column(
        SAEnum(CapabilityGrantStatus, values_callable=lambda x: [i.value for i in x])
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="capability_grants")
    agent_session: Mapped[AgentSession | None] = relationship(back_populates="grants")


class KnowledgeAtom(Base):
    __tablename__ = "knowledge_atoms"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    source_type: Mapped[str] = mapped_column(String(64))
    source_id: Mapped[str] = mapped_column(String(64))
    atom_type: Mapped[KnowledgeAtomType] = mapped_column(
        SAEnum(KnowledgeAtomType, values_callable=lambda x: [i.value for i in x])
    )
    title: Mapped[str] = mapped_column(String(255))
    summary: Mapped[str] = mapped_column(Text)
    status: Mapped[KnowledgeAtomStatus] = mapped_column(
        SAEnum(KnowledgeAtomStatus, values_callable=lambda x: [i.value for i in x])
    )
    tags: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict)
    created_by_agent_id: Mapped[str | None] = mapped_column(UUIDColumn, ForeignKey("agents.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="knowledge_atoms")
    created_by_agent: Mapped[Agent | None] = relationship(back_populates="atoms")


class SecondBrainUpdate(Base):
    __tablename__ = "second_brain_updates"

    id: Mapped[str] = mapped_column(UUIDColumn, primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(UUIDColumn, ForeignKey("runs.id", ondelete="CASCADE"))
    status: Mapped[SecondBrainUpdateStatus] = mapped_column(
        SAEnum(SecondBrainUpdateStatus, values_callable=lambda x: [i.value for i in x])
    )
    input_atoms: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    created_notes: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    updated_notes: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    skipped_duplicates: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    warnings: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    run: Mapped[Run] = relationship(back_populates="second_brain_updates")


@event.listens_for(Event, "before_update", propagate=True)
def prevent_event_update(_: Any, __: Any, target: Event) -> None:
    raise RuntimeError(f"events is append-only; attempted update on {target.id}")


@event.listens_for(Event, "before_delete", propagate=True)
def prevent_event_delete(_: Any, __: Any, target: Event) -> None:
    raise RuntimeError(f"events is append-only; attempted delete on {target.id}")
