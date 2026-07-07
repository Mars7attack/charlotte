from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from charlotte.config.settings import Settings
from charlotte.context.broker import ContextBroker
from charlotte.persistence.event_store import EventStore
from charlotte.sandbox.manager import SandboxManager


@dataclass(slots=True)
class ToolContext:
    session: Session
    settings: Settings
    event_store: EventStore
    run_id: str
    workflow_action_id: str | None = None
    agent_session_id: str | None = None
    goal_id: str | None = None
    sandbox_session_id: str | None = None
    parent_tool_call_id: str | None = None
    tool_call_id: str | None = None
    capability_grant_id: str | None = None
    granted_capabilities: list[str] = field(default_factory=list)
    agent_role: str | None = None
    run_config: dict[str, Any] = field(default_factory=dict)
    sandbox_manager: SandboxManager | None = None
    context_broker: ContextBroker | None = None
