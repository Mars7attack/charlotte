from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.config.settings import Settings
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import Agent, EventType


@dataclass(slots=True, frozen=True)
class AgentDefinition:
    slug: str
    label: str
    role: str
    enabled: bool
    level: str
    agent_type: str
    team: str
    parent_role: str | None
    default_model: str | None
    capabilities: list[str]
    prompt_path: str
    output_contract: str | None
    allowed_session_types: list[str]
    domain: str | None
    budget: dict[str, Any]
    metadata: dict[str, Any]

    def prompt_file(self, repo_root: Path) -> Path:
        return (repo_root / self.prompt_path).resolve()

    def to_config_payload(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["enabled"] = self.enabled
        return payload


class AgentRegistry:
    def __init__(
        self,
        *,
        session: Session,
        settings: Settings,
        event_store: EventStore | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.event_store = event_store
        self._definitions: dict[str, AgentDefinition] = {}

    def load(self) -> dict[str, AgentDefinition]:
        agents_config = self.settings.agents_config.get("agents", {})
        if not isinstance(agents_config, dict):
            raise RuntimeError("packages/config/agents.yaml must expose an 'agents' mapping.")

        definitions: dict[str, AgentDefinition] = {}
        for slug, payload in agents_config.items():
            if not isinstance(payload, dict):
                raise RuntimeError(f"Agent config for {slug} must be an object.")

            prompt_path = str(payload.get("prompt_path") or "").strip()
            definition = AgentDefinition(
                slug=slug,
                label=str(payload.get("label") or slug.replace("_", " ").title()).strip(),
                role=str(payload.get("role") or slug).strip(),
                enabled=bool(payload.get("enabled", False)),
                level=str(payload.get("level") or "phase03").strip(),
                agent_type=str(payload.get("agent_type") or "supervisor").strip(),
                team=str(payload.get("team") or "core").strip(),
                parent_role=str(payload.get("parent_role") or "").strip() or None,
                default_model=str(payload.get("default_model") or "").strip() or None,
                capabilities=[str(item).strip() for item in payload.get("capabilities", []) if str(item).strip()],
                prompt_path=prompt_path,
                output_contract=str(payload.get("output_contract") or "").strip() or None,
                allowed_session_types=[
                    str(item).strip() for item in payload.get("allowed_session_types", []) if str(item).strip()
                ],
                domain=str(payload.get("domain") or "").strip() or None,
                budget=dict(payload.get("budget") or {}),
                metadata={key: value for key, value in payload.items() if key not in {
                    "label",
                    "role",
                    "enabled",
                    "level",
                    "agent_type",
                    "team",
                    "parent_role",
                    "default_model",
                    "capabilities",
                    "prompt_path",
                    "output_contract",
                    "allowed_session_types",
                    "domain",
                    "budget",
                }},
            )
            if not prompt_path:
                raise RuntimeError(f"Agent {slug} must declare a prompt_path.")
            definitions[slug] = definition

        self._definitions = definitions
        return definitions

    def sync_to_database(self) -> dict[str, AgentDefinition]:
        definitions = self._definitions or self.load()
        existing = {
            agent.slug: agent
            for agent in self.session.scalars(select(Agent).order_by(Agent.slug.asc())).all()
        }
        for slug, definition in definitions.items():
            agent = existing.get(slug)
            payload = definition.to_config_payload()
            if agent is None:
                agent = Agent(
                    slug=slug,
                    label=definition.label,
                    role=definition.role,
                    is_active=definition.enabled,
                    config=payload,
                )
                self.session.add(agent)
                self.session.flush()
                continue
            agent.label = definition.label
            agent.role = definition.role
            agent.is_active = definition.enabled
            agent.config = payload
        return definitions

    def load_and_sync(self, *, run_id: str | None = None) -> dict[str, AgentDefinition]:
        definitions = self.sync_to_database()
        if run_id and self.event_store is not None:
            active_roles = [definition.role for definition in definitions.values() if definition.enabled]
            self.event_store.append_event(
                run_id=run_id,
                source_type="agent_registry",
                source_id=run_id,
                event_type=EventType.AGENT_REGISTRY_LOADED,
                summary="Agent registry loaded and synchronized.",
                payload={
                    "active_roles": active_roles,
                    "active_agents": [definition.slug for definition in definitions.values() if definition.enabled],
                },
            )
        return definitions

    def all(self) -> dict[str, AgentDefinition]:
        return self._definitions or self.load()

    def get(self, role: str) -> AgentDefinition | None:
        definitions = self._definitions or self.load()
        return definitions.get(role)

    def require(self, role: str) -> AgentDefinition:
        definition = self.get(role)
        if definition is None:
            raise RuntimeError(f"Agent role {role} is not declared in packages/config/agents.yaml.")
        return definition

    def require_active(self, role: str) -> AgentDefinition:
        definition = self.require(role)
        if not definition.enabled:
            raise RuntimeError(f"Agent role {role} is disabled.")
        return definition

    def require_subagent_permission(
        self,
        *,
        supervisor_role: str,
        subagent_role: str,
        session_type: str,
    ) -> AgentDefinition:
        definition = self.require_active(subagent_role)
        if definition.agent_type != "subagent":
            raise RuntimeError(f"Agent role {subagent_role} is not a subagent.")
        if definition.parent_role != supervisor_role:
            raise RuntimeError(
                f"Subagent {subagent_role} can only be launched by {definition.parent_role}, not {supervisor_role}."
            )
        if definition.allowed_session_types and session_type not in definition.allowed_session_types:
            raise RuntimeError(
                f"Subagent {subagent_role} cannot run in session type {session_type}."
            )
        return definition
