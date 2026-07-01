from __future__ import annotations

from sqlalchemy import select

from charlotte.config.settings import get_settings
from charlotte.graph.bootstrap_observable_run import build_bootstrap_observable_run_graph
from charlotte.graph.goal_control_plane_run import build_goal_control_plane_run_graph
from charlotte.graph.nodes import BootstrapObservableNodes, GoalControlPlaneNodes
from charlotte.llm.openrouter import ChatCompletionResult
from charlotte.persistence.models import (
    Goal,
    GoalPriority,
    GoalStatus,
    GraphCheckpoint,
    GraphCheckpointStatus,
    Run,
    RunStatus,
)
from charlotte.workers.jobs import _invoke_run_graph


def fake_chat_completion(self, **_: object) -> ChatCompletionResult:
    return ChatCompletionResult(
        model="openai/gpt-4.1-mini",
        content="Summary\n\nCandidate Sub-goals\n- Define the learner workflow\n- Resolve architecture edge cases\n- Keep a backlog of optional polish\n\nRisk\n- Main risk",
        input_tokens=100,
        output_tokens=40,
        latency_ms=200,
        payload={},
    )


def test_bootstrap_graph_runs_end_to_end_with_mocked_llm(db_session, monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr("charlotte.llm.openrouter.OpenRouterClient.chat_completion", fake_chat_completion)

    run = Run(
        title="Smoke Charlotte",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="bootstrap_observable",
        status=RunStatus.CREATED,
        global_goal="Bootstrap observable run",
        config={"graph_mode": "bootstrap_observable"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Bootstrap observable run",
        description="Goal",
        status=GoalStatus.NOT_STARTED,
        priority=GoalPriority.REQUIRED,
        participants=["project_director"],
        validation_criteria={},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.commit()

    nodes = BootstrapObservableNodes(session=db_session, settings=settings)
    graph = build_bootstrap_observable_run_graph(nodes)
    graph.invoke({"run_id": run.id})
    db_session.refresh(run)
    db_session.refresh(goal)

    assert run.status == RunStatus.COMPLETED
    assert goal.status == GoalStatus.VALIDATED
    assert any(event.event_type.value == "run_completed" for event in run.events)


def test_goal_control_plane_graph_persists_control_plane_chain(db_session, monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr("charlotte.llm.openrouter.OpenRouterClient.chat_completion", fake_chat_completion)

    run = Run(
        title="Goal Control Plane",
        initial_prompt="Creer un mini-SaaS pour transformer des cours en fiches de revision.",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Drive a control plane run",
        config={"graph_mode": "goal_control_plane"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Global goal",
        description="Goal",
        status=GoalStatus.NOT_STARTED,
        priority=GoalPriority.REQUIRED,
        participants=["project_director"],
        validation_criteria={},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.commit()

    nodes = GoalControlPlaneNodes(session=db_session, settings=settings)
    graph = build_goal_control_plane_run_graph(nodes)
    graph.invoke({"run_id": run.id})
    db_session.refresh(run)

    assert run.status == RunStatus.COMPLETED
    assert len(run.goals) >= 3
    assert len(run.triggers) >= 3
    assert len(run.workflow_actions) >= 3
    assert len(run.work_sessions) >= 1
    assert len(run.decisions) >= 1
    assert len(run.role_snapshots) >= 2
    event_types = [event.event_type.value for event in run.events]
    assert "decision_proposed" in event_types
    assert "control_loop_completed" in event_types or "control_loop_paused" in event_types


def test_goal_control_plane_graph_keeps_run_running_when_paused(db_session, monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr("charlotte.llm.openrouter.OpenRouterClient.chat_completion", fake_chat_completion)

    original_load_yaml = settings.load_yaml

    def fake_load_yaml(file_name: str):
        if file_name == "autonomy.yaml":
            return {
                "dangerous_autonomy": {"enabled": False},
                "goal_engine": {"enabled": True},
                "control_plane": {"enabled": True, "max_iterations": 0},
            }
        return original_load_yaml(file_name)

    monkeypatch.setattr(settings.__class__, "load_yaml", lambda self, file_name: fake_load_yaml(file_name))

    run = Run(
        title="Goal Control Plane Paused",
        initial_prompt="Creer un mini-SaaS pour transformer des cours en fiches de revision.",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Drive a control plane run",
        config={"graph_mode": "goal_control_plane"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Global goal",
        description="Goal",
        status=GoalStatus.NOT_STARTED,
        priority=GoalPriority.REQUIRED,
        participants=["project_director"],
        validation_criteria={},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.commit()

    nodes = GoalControlPlaneNodes(session=db_session, settings=settings)
    graph = build_goal_control_plane_run_graph(nodes)
    graph.invoke({"run_id": run.id})
    db_session.refresh(run)

    assert run.status == RunStatus.RUNNING
    assert run.ended_at is None
    assert run.stop_reason == "iteration_limit_reached"
    assert any(event.event_type.value == "control_loop_paused" for event in run.events)


def test_continue_run_resumes_from_checkpoint_without_replaying_llm(db_session, monkeypatch) -> None:
    settings = get_settings()
    call_count = {"value": 0}

    def counting_chat_completion(self, **_: object) -> ChatCompletionResult:
        call_count["value"] += 1
        return fake_chat_completion(self, **_)

    monkeypatch.setattr("charlotte.llm.openrouter.OpenRouterClient.chat_completion", counting_chat_completion)

    original_load_yaml = settings.load_yaml
    max_iterations = {"value": 1}

    def fake_load_yaml(file_name: str):
        payload = original_load_yaml(file_name)
        if file_name == "autonomy.yaml":
            return {
                **payload,
                "control_plane": {
                    **payload.get("control_plane", {}),
                    "enabled": True,
                    "max_iterations": max_iterations["value"],
                },
            }
        return payload

    monkeypatch.setattr(settings.__class__, "load_yaml", lambda self, file_name: fake_load_yaml(file_name))
    monkeypatch.setattr("charlotte.workers.jobs.settings", settings)

    run = Run(
        title="Goal Control Plane Resume",
        initial_prompt="Creer un mini-SaaS pour transformer des cours en fiches de revision.",
        mode="goal_control_plane",
        status=RunStatus.CREATED,
        global_goal="Drive a control plane run",
        config={"graph_mode": "goal_control_plane"},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Global goal",
        description="Goal",
        status=GoalStatus.NOT_STARTED,
        priority=GoalPriority.REQUIRED,
        participants=["project_director"],
        validation_criteria={},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.commit()

    _invoke_run_graph(run.id)
    db_session.refresh(run)

    assert run.status == RunStatus.RUNNING
    assert run.stop_reason == "iteration_limit_reached"
    assert call_count["value"] == 1

    latest_checkpoint = db_session.scalar(
        select(GraphCheckpoint)
        .where(GraphCheckpoint.run_id == run.id, GraphCheckpoint.graph_name == "goal_control_plane_run")
        .order_by(GraphCheckpoint.sequence_number.desc())
    )
    assert latest_checkpoint is not None
    assert latest_checkpoint.checkpoint_status == GraphCheckpointStatus.COMPLETED
    assert latest_checkpoint.resume_node_name == "dispatch_next_action"

    max_iterations["value"] = 4
    _invoke_run_graph(run.id, resume=True)
    db_session.refresh(run)

    assert run.status == RunStatus.COMPLETED
    assert run.stop_reason == "actions_drained"
    assert call_count["value"] == 1
    assert len(run.workflow_actions) >= 3
