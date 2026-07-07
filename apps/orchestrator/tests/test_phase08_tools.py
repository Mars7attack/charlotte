from __future__ import annotations

import pytest

from charlotte.config.settings import get_settings
from charlotte.github.policy import validate_github_write
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    CapabilityGrant,
    CapabilityGrantStatus,
    Event,
    EventType,
    RepoTask,
    Run,
    RunStatus,
    SandboxArtifact,
    SandboxCommand,
    SandboxCommandStatus,
    SandboxSession,
    SandboxSessionStatus,
    ToolCall,
    ToolCallStatus,
)
from charlotte.tools.executor import ToolExecutor
from charlotte.tools.registry import build_default_registry
from charlotte.tools.tool_context import ToolContext


def test_tool_executor_persists_repo_exploration_chain(db_session) -> None:
    settings = get_settings()
    run = Run(
        title="Phase 08 tools",
        initial_prompt="Inspect the repo.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Inspect repo",
        config={"network_access": "none"},
    )
    db_session.add(run)
    db_session.flush()
    event_store = EventStore(db_session)
    executor = ToolExecutor(build_default_registry())

    result = executor.execute(
        tool_name="repo.explore",
        context=ToolContext(
            session=db_session,
            settings=settings,
            event_store=event_store,
            run_id=run.id,
            run_config=run.config,
            agent_role="project_director",
        ),
        input_payload={"target": "apps/orchestrator/charlotte/sandbox", "query": "LocalSandboxProvider"},
        reason="test repo exploration",
    )
    db_session.commit()

    assert result["status"] == "completed"
    assert db_session.query(RepoTask).filter_by(run_id=run.id, status="completed").count() == 1
    assert db_session.query(ToolCall).filter_by(run_id=run.id, status=ToolCallStatus.COMPLETED).count() == 1
    assert db_session.query(Event).filter_by(run_id=run.id).count() >= 3


def test_tool_executor_runs_prototype_task_and_persists_sandbox_evidence(db_session) -> None:
    settings = get_settings()
    run = Run(
        title="Phase 08 prototype",
        initial_prompt="Run a bounded prototype.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Run prototype",
        config={"network_access": "none"},
    )
    db_session.add(run)
    db_session.flush()
    event_store = EventStore(db_session)
    executor = ToolExecutor(build_default_registry())

    result = executor.execute(
        tool_name="prototype.run",
        context=ToolContext(
            session=db_session,
            settings=settings,
            event_store=event_store,
            run_id=run.id,
            run_config=run.config,
            agent_role="tech_expert",
        ),
        input_payload={
            "objective": "Verify bounded prototype artifact capture.",
            "hypotheses": ["A sandbox command can create an auditable artifact."],
            "files": [
                {
                    "path": "prototype_task.py",
                    "content": (
                        "from pathlib import Path\n"
                        "Path('../artifacts/result.txt').write_text('prototype-ok', encoding='utf-8')\n"
                        "print('prototype-ok')\n"
                    ),
                }
            ],
            "commands": [
                {
                    "command": ["python3", "prototype_task.py"],
                    "cwd": ".",
                    "timeout_ms": 30_000,
                    "network_scope": "none",
                }
            ],
        },
        reason="test prototype execution",
    )
    db_session.commit()

    assert result["status"] == "completed"
    assert result["report"]["test_results"]["status"] == "passed"
    assert result["report"]["artifacts"][0]["relative_path"] == "result.txt"
    assert db_session.query(CapabilityGrant).filter_by(run_id=run.id, status=CapabilityGrantStatus.GRANTED).count() == 1
    tool_call = db_session.query(ToolCall).filter_by(run_id=run.id, tool_name="prototype.run").one()
    assert tool_call.status == ToolCallStatus.COMPLETED
    assert tool_call.sandbox_session_id == result["sandbox_session_id"]
    sandbox_session = db_session.query(SandboxSession).filter_by(run_id=run.id).one()
    assert sandbox_session.status == SandboxSessionStatus.COMPLETED
    assert sandbox_session.snapshot_path
    command = db_session.query(SandboxCommand).filter_by(sandbox_session_id=sandbox_session.id).one()
    assert command.status == SandboxCommandStatus.COMPLETED
    assert command.stdout_preview == "prototype-ok\n"
    artifact = db_session.query(SandboxArtifact).filter_by(sandbox_session_id=sandbox_session.id).one()
    assert artifact.relative_path == "result.txt"
    assert artifact.summary == "prototype-ok"
    event_types = {event.event_type for event in db_session.query(Event).filter_by(run_id=run.id).all()}
    assert {
        EventType.CAPABILITY_GRANT_CREATED,
        EventType.TOOL_CALLED,
        EventType.PROTOTYPE_TASK_STARTED,
        EventType.SANDBOX_COMMAND_EXECUTED,
        EventType.SANDBOX_ARTIFACT_CREATED,
        EventType.PROTOTYPE_TASK_COMPLETED,
    } <= event_types


def test_tool_executor_denies_partial_capability_grants_authoritatively(db_session) -> None:
    settings = get_settings()
    run = Run(
        title="Phase 08 denied capability",
        initial_prompt="Inspect the repo with a forbidden capability.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Inspect repo",
        config={"network_access": "none"},
    )
    db_session.add(run)
    db_session.flush()
    event_store = EventStore(db_session)
    executor = ToolExecutor(build_default_registry())

    result = executor.execute(
        tool_name="repo.explore",
        context=ToolContext(
            session=db_session,
            settings=settings,
            event_store=event_store,
            run_id=run.id,
            run_config=run.config,
            agent_role="project_director",
        ),
        input_payload={"target": "apps/orchestrator", "query": "sandbox"},
        requested_capabilities=["read_repo", "access_secrets"],
        reason="test denied capability",
    )
    db_session.commit()

    assert result["status"] == "denied"
    assert db_session.query(RepoTask).filter_by(run_id=run.id).count() == 0
    grant = db_session.query(CapabilityGrant).filter_by(run_id=run.id).one()
    assert grant.status == CapabilityGrantStatus.DENIED
    assert grant.denied_capabilities == ["access_secrets"]
    tool_call = db_session.query(ToolCall).filter_by(run_id=run.id, tool_name="repo.explore").one()
    assert tool_call.status == ToolCallStatus.DENIED


def test_github_write_tools_are_bounded_and_use_server_side_credentials(db_session) -> None:
    settings = get_settings().model_copy(update={"github_token": ""})
    run = Run(
        title="Phase 08 GitHub tools",
        initial_prompt="Prepare a bounded GitHub operation.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="GitHub dry run",
        config={"network_access": "github_api"},
    )
    db_session.add(run)
    db_session.flush()
    event_store = EventStore(db_session)
    executor = ToolExecutor(build_default_registry())

    result = executor.execute(
        tool_name="github.create_branch",
        context=ToolContext(
            session=db_session,
            settings=settings,
            event_store=event_store,
            run_id=run.id,
            run_config=run.config,
            agent_role="project_director",
        ),
        input_payload={
            "owner": "openai",
            "repo": "example",
            "branch_name": "charlotte/run-run1/prototype",
            "sha": "abc123",
            "github_token": "payload-token-must-not-be-used",
        },
        reason="test github dry run",
    )
    db_session.commit()

    assert result["status"] == "dry_run"
    assert result["operation"]["reason"] == "GITHUB_TOKEN is not configured."
    tool_call = db_session.query(ToolCall).filter_by(run_id=run.id, tool_name="github.create_branch").one()
    assert tool_call.input_payload["github_token"] == "[redacted]"

    with pytest.raises(RuntimeError, match="protected branch"):
        validate_github_write(branch_name="main")


def test_github_tools_require_github_api_network_scope(db_session) -> None:
    settings = get_settings().model_copy(update={"github_token": ""})
    run = Run(
        title="Phase 08 GitHub wrong scope",
        initial_prompt="Try GitHub with package registry network.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="GitHub scope guard",
        config={"network_access": "package_registry"},
    )
    db_session.add(run)
    db_session.flush()
    executor = ToolExecutor(build_default_registry())

    with pytest.raises(RuntimeError, match="network_access=github_api"):
        executor.execute(
            tool_name="github.create_branch",
            context=ToolContext(
                session=db_session,
                settings=settings,
                event_store=EventStore(db_session),
                run_id=run.id,
                run_config=run.config,
                agent_role="project_director",
            ),
            input_payload={
                "owner": "openai",
                "repo": "example",
                "branch_name": "charlotte/run-run1/prototype",
                "sha": "abc123",
            },
            reason="test github wrong scope",
        )
