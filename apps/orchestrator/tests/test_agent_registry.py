from __future__ import annotations

import pytest
from sqlalchemy import select

from charlotte.agents.registry import AgentRegistry
from charlotte.config.settings import get_settings
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import Agent, Run, RunStatus


def test_agent_registry_loads_and_syncs_phase03_agents(db_session) -> None:
    settings = get_settings()
    run = Run(
        title="Registry Smoke",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Registry smoke",
        config={},
    )
    db_session.add(run)
    db_session.commit()

    registry = AgentRegistry(session=db_session, settings=settings, event_store=EventStore(db_session))
    definitions = registry.load_and_sync(run_id=run.id)
    db_session.commit()

    assert {
        "project_director",
        "product_supervisor",
        "cto_supervisor",
        "review_supervisor",
        "marketing_supervisor",
    }.issubset(definitions)
    product_supervisor = db_session.scalar(select(Agent).where(Agent.slug == "product_supervisor"))
    assert product_supervisor is not None
    assert product_supervisor.is_active is True
    assert any(event.event_type.value == "agent_registry_loaded" for event in run.events)


def test_agent_registry_enforces_subagent_supervisor_rules(db_session) -> None:
    settings = get_settings()
    registry = AgentRegistry(session=db_session, settings=settings)
    registry.load()

    allowed = registry.require_subagent_permission(
        supervisor_role="product_supervisor",
        subagent_role="product_scope_agent",
        session_type="product_discovery_scope",
    )
    assert allowed.slug == "product_scope_agent"

    with pytest.raises(RuntimeError):
        registry.require_subagent_permission(
            supervisor_role="cto_supervisor",
            subagent_role="product_scope_agent",
            session_type="product_discovery_scope",
        )
