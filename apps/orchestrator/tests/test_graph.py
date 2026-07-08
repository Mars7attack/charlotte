from __future__ import annotations

import json

from sqlalchemy import select

from charlotte.config.settings import get_settings
from charlotte.graph.bootstrap_observable_run import build_bootstrap_observable_run_graph
from charlotte.graph.goal_control_plane_run import build_goal_control_plane_run_graph
from charlotte.graph.nodes import BootstrapObservableNodes, GoalControlPlaneNodes
from charlotte.llm.openrouter import ChatCompletionResult, OpenRouterProviderError
from charlotte.persistence.models import (
    Goal,
    GoalPriority,
    GoalStatus,
    GraphCheckpoint,
    GraphCheckpointStatus,
    Run,
    RunStatus,
)
from charlotte.workers.jobs import (
    RUN_ACTOR_TIME_LIMIT_MS,
    WORK_SESSION_ACTOR_TIME_LIMIT_MS,
    _invoke_run_graph,
    _maybe_schedule_continue_run,
    _run_graph_job,
    continue_run,
    run_work_session,
    start_run,
)


def fake_chat_completion(self, **_: object) -> ChatCompletionResult:
    messages = _.get("messages") or []
    system_prompt = str(messages[0]["content"]) if messages else ""
    content: str
    if "Product Scope Agent" in system_prompt:
        content = json.dumps(
            {
                "schema_name": "subagent_report",
                "schema_version": "1.0",
                "contract_version": "1.0",
                "agent": "product_scope_agent",
                "task": "Scope the user problem and MVP boundary.",
                "summary": "Students need a focused revision workflow with explicit MVP boundaries.",
                "findings": [
                    {
                        "title": "Primary user",
                        "detail": "A solo student wants a lightweight study assistant built from existing course notes.",
                        "confidence": 0.82,
                        "evidence": ["initial brief"],
                    }
                ],
                "recommendations": ["Start with flashcards, quizzes, and a revision calendar."],
                "decisions_proposed": [],
                "risks": ["Scope could drift toward a full LMS."],
                "blockers": [],
                "artifacts_created": [],
                "evidence": ["initial prompt"],
                "second_brain_candidates": [],
            }
        )
    elif "CTO Architecture Agent" in system_prompt:
        content = json.dumps(
            {
                "schema_name": "subagent_report",
                "schema_version": "1.0",
                "contract_version": "1.0",
                "agent": "cto_architecture_agent",
                "task": "Compare delivery options and technical constraints.",
                "summary": "A pragmatic web stack with asynchronous generation is feasible for the initial MVP.",
                "findings": [
                    {
                        "title": "Core architecture",
                        "detail": "A web app with asynchronous content generation keeps the first release tractable.",
                        "confidence": 0.8,
                        "evidence": ["initial brief"],
                    }
                ],
                "recommendations": ["Keep ingestion narrow and defer advanced collaboration."],
                "decisions_proposed": [],
                "risks": ["LLM cost and latency can degrade user feedback loops."],
                "blockers": [],
                "artifacts_created": [],
                "evidence": ["initial prompt"],
                "second_brain_candidates": [],
            }
        )
    elif "Product Supervisor" in system_prompt:
        content = json.dumps(
            {
                "schema_name": "supervisor_rollup_report",
                "schema_version": "1.0",
                "contract_version": "1.0",
                "supervisor": "product_supervisor",
                "phase": "phase03",
                "subagents_used": ["product_scope_agent"],
                "synthesis": "The product MVP should help students convert notes into flashcards, quizzes, and a revision plan.",
                "validated_findings": [
                    {
                        "title": "MVP scope",
                        "detail": "The first release should stay centered on note ingestion, study assets, and planning.",
                        "confidence": 0.84,
                        "evidence": ["product subagent"],
                    }
                ],
                "decisions_proposed": [],
                "decisions_to_arbitrate": [],
                "risks": ["Users may expect OCR or PDF parsing immediately."],
                "blockers": [],
                "open_questions": ["How much import fidelity is needed for the first release?"],
                "artifacts_created": [],
                "second_brain_candidates": [],
                "recommended_next_action": "review_task",
            }
        )
    elif "CTO Supervisor" in system_prompt:
        content = json.dumps(
            {
                "schema_name": "supervisor_rollup_report",
                "schema_version": "1.0",
                "contract_version": "1.0",
                "supervisor": "cto_supervisor",
                "phase": "phase03",
                "subagents_used": ["cto_architecture_agent"],
                "synthesis": "A web MVP backed by asynchronous content generation and observable jobs is feasible.",
                "validated_findings": [
                    {
                        "title": "Architecture",
                        "detail": "Keep ingestion, generation, and study plan assembly observable and bounded.",
                        "confidence": 0.81,
                        "evidence": ["cto subagent"],
                    }
                ],
                "decisions_proposed": [],
                "decisions_to_arbitrate": [],
                "risks": ["Generation latency could feel long without progress feedback."],
                "blockers": [],
                "open_questions": ["Should the MVP support only pasted text before file imports?"],
                "artifacts_created": [],
                "second_brain_candidates": [],
                "recommended_next_action": "review_task",
            }
        )
    elif "Review Supervisor" in system_prompt:
        content = json.dumps(
            {
                "schema_name": "review_report",
                "schema_version": "1.0",
                "contract_version": "1.0",
                "contradictions": [],
                "risks": ["Import complexity may exceed the MVP timeline."],
                "missing_elements": [],
                "overall_signal": "risk",
                "rationale": "The product and technical rollups are aligned, but file import scope should stay constrained.",
                "recommended_iterations": ["Confirm the MVP import boundary before implementation."],
                "final_recommendation": "Proceed after confirming the ingestion boundary.",
            }
        )
    else:
        content = (
            "Summary\n\n"
            "A focused study assistant can ship with a clear Product and CTO split.\n\n"
            "Candidate Sub-goals\n"
            "- Product discovery scope for the requested product\n"
            "- CTO architecture feasibility for the requested product\n"
            "- Cross-functional delivery risk review\n\n"
            "Risk\n"
            "- The scope could expand beyond a first MVP."
        )
    return ChatCompletionResult(
        model="openai/gpt-4.1-mini",
        content=content,
        input_tokens=100,
        output_tokens=40,
        cost=None,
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

    assert run.status == RunStatus.RUNNING
    assert run.stop_reason in {
        "incomplete_required_outputs",
        "missing_required_metrics",
        "missing_required_exports",
        "required_goals_not_validated",
        "final_review_required",
        "arbitration_required",
        "second_brain_candidates_pending",
        "iteration_limit_reached",
    }
    assert len(run.goals) >= 3
    assert len(run.triggers) >= 2
    assert len(run.workflow_actions) >= 2
    assert len(run.work_sessions) >= 2
    assert len(run.decisions) >= 2
    assert len(run.artifacts) == 5
    assert all(artifact.current_version_id for artifact in run.artifacts)
    assert all(artifact.current_version is not None for artifact in run.artifacts)
    assert len(run.role_snapshots) >= 5
    assert {work_session.domain for work_session in run.work_sessions} >= {"product", "cto"}
    assert all(agent_session.output_contract for agent_session in run.agent_sessions if agent_session.work_session_id)
    assert any(agent_session.output_contract == "review_report" for agent_session in run.agent_sessions)
    event_types = [event.event_type.value for event in run.events]
    assert "decision_proposed" in event_types
    assert "supervisor_rollup_created" in event_types
    assert "agent_output_validated" in event_types
    assert "review_report_created" in event_types
    assert "artifact_version_created" in event_types
    assert "artifact_review_completed" in event_types
    assert "control_loop_paused" in event_types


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


def test_latest_resume_target_can_only_be_claimed_once(db_session) -> None:
    settings = get_settings()
    run = Run(
        title="Resume Claim Once",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Claim checkpoint once",
        config={"graph_mode": "goal_control_plane"},
    )
    db_session.add(run)
    db_session.flush()
    checkpoint = GraphCheckpoint(
        run_id=run.id,
        graph_name="goal_control_plane_run",
        node_name="finish_or_pause_control_loop",
        resume_node_name="dispatch_next_action",
        sequence_number=1,
        checkpoint_status=GraphCheckpointStatus.COMPLETED,
        state_payload={"run_id": run.id, "control_loop_reason": "iteration_limit_reached"},
        error_payload=None,
    )
    db_session.add(checkpoint)
    db_session.commit()

    nodes = GoalControlPlaneNodes(session=db_session, settings=settings)
    first = nodes.checkpoints.latest_resume_target(run_id=run.id, graph_name="goal_control_plane_run")
    second = nodes.checkpoints.latest_resume_target(run_id=run.id, graph_name="goal_control_plane_run")
    db_session.refresh(checkpoint)

    assert first is not None
    assert first.node_name == "dispatch_next_action"
    assert second is None
    assert checkpoint.consumed_at is not None


def test_run_graph_job_auto_schedules_continue_run_after_iteration_limit(db_session, monkeypatch) -> None:
    settings = get_settings()
    scheduled: list[str] = []

    original_load_yaml = settings.load_yaml

    def fake_load_yaml(file_name: str):
        payload = original_load_yaml(file_name)
        if file_name == "autonomy.yaml":
            return {
                **payload,
                "control_plane": {
                    **payload.get("control_plane", {}),
                    "enabled": True,
                    "max_iterations": 1,
                },
            }
        return payload

    monkeypatch.setattr(settings.__class__, "load_yaml", lambda self, file_name: fake_load_yaml(file_name))
    monkeypatch.setattr("charlotte.workers.jobs.settings", settings)
    monkeypatch.setattr("charlotte.workers.jobs.continue_run.send", lambda run_id: scheduled.append(run_id))
    monkeypatch.setattr("charlotte.llm.openrouter.OpenRouterClient.chat_completion", fake_chat_completion)

    run = Run(
        title="Auto Resume Schedule",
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

    _run_graph_job(run.id)
    db_session.refresh(run)

    assert run.status == RunStatus.RUNNING
    assert run.stop_reason == "iteration_limit_reached"
    assert scheduled == [run.id]


def test_worker_actors_use_configured_time_limits() -> None:
    assert RUN_ACTOR_TIME_LIMIT_MS == 3_600_000
    assert WORK_SESSION_ACTOR_TIME_LIMIT_MS == 3_600_000
    assert start_run.options["time_limit"] == RUN_ACTOR_TIME_LIMIT_MS
    assert continue_run.options["time_limit"] == RUN_ACTOR_TIME_LIMIT_MS
    assert run_work_session.options["time_limit"] == WORK_SESSION_ACTOR_TIME_LIMIT_MS


def test_auto_resume_is_not_scheduled_for_non_iteration_pauses(db_session, monkeypatch) -> None:
    scheduled: list[str] = []
    monkeypatch.setattr("charlotte.workers.jobs.continue_run.send", lambda run_id: scheduled.append(run_id))

    run = Run(
        title="Do Not Auto Resume",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="goal_control_plane",
        status=RunStatus.RUNNING,
        global_goal="Pause should not auto resume",
        config={"graph_mode": "goal_control_plane"},
        stop_reason="failed_actions_present",
    )
    db_session.add(run)
    db_session.commit()

    assert _maybe_schedule_continue_run(run.id) is False
    assert scheduled == []


def test_continue_run_resumes_from_checkpoint_without_replaying_llm(db_session, monkeypatch) -> None:
    settings = get_settings()
    seen_roles: list[str] = []

    def counting_chat_completion(self, **_: object) -> ChatCompletionResult:
        messages = _.get("messages") or []
        system_prompt = str(messages[0]["content"]) if messages else ""
        if "Product Scope Agent" in system_prompt:
            seen_roles.append("product_scope_agent")
        elif "Product Supervisor" in system_prompt:
            seen_roles.append("product_supervisor")
        elif "CTO Architecture Agent" in system_prompt:
            seen_roles.append("cto_architecture_agent")
        elif "CTO Supervisor" in system_prompt:
            seen_roles.append("cto_supervisor")
        elif "Review Supervisor" in system_prompt:
            seen_roles.append("review_supervisor")
        else:
            seen_roles.append("project_director")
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
    assert seen_roles.count("project_director") == 1

    latest_checkpoint = db_session.scalar(
        select(GraphCheckpoint)
        .where(GraphCheckpoint.run_id == run.id, GraphCheckpoint.graph_name == "goal_control_plane_run")
        .order_by(GraphCheckpoint.sequence_number.desc())
    )
    assert latest_checkpoint is not None
    assert latest_checkpoint.checkpoint_status == GraphCheckpointStatus.COMPLETED
    assert latest_checkpoint.resume_node_name == "dispatch_next_action"

    max_iterations["value"] = 16
    _invoke_run_graph(run.id, resume=True)
    db_session.refresh(run)

    assert run.status == RunStatus.RUNNING
    assert run.stop_reason in {
        "incomplete_required_outputs",
        "missing_required_metrics",
        "missing_required_exports",
        "required_goals_not_validated",
        "final_review_required",
        "arbitration_required",
        "second_brain_candidates_pending",
        "iteration_limit_reached",
    }
    required_goals = [goal for goal in run.goals if goal.priority == GoalPriority.REQUIRED]
    assert required_goals
    assert all(goal.status == GoalStatus.VALIDATED for goal in required_goals)
    assert seen_roles.count("project_director") == 1
    assert {"product_supervisor", "cto_supervisor"}.issubset(set(seen_roles))
    assert len(run.workflow_actions) >= 2


def test_resume_does_not_mark_run_completed_when_failed_actions_remain(db_session, monkeypatch) -> None:
    settings = get_settings()

    def partial_failure_chat_completion(self, **_: object) -> ChatCompletionResult:
        messages = _.get("messages") or []
        system_prompt = str(messages[0]["content"]) if messages else ""
        if "CTO Architecture Agent" in system_prompt:
            raise OpenRouterProviderError(
                "OpenRouter chat completion failed.",
                payload={"message": "OpenRouter chat completion failed.", "status_code": 429},
                latency_ms=50,
            )
        return fake_chat_completion(self, **_)

    monkeypatch.setattr("charlotte.llm.openrouter.OpenRouterClient.chat_completion", partial_failure_chat_completion)
    monkeypatch.setattr("charlotte.workers.jobs.settings", settings)

    run = Run(
        title="Goal Control Plane Failure Resume",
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
    assert run.status == RunStatus.FAILED

    _invoke_run_graph(run.id, resume=True)
    db_session.refresh(run)

    assert run.status == RunStatus.RUNNING
    assert run.stop_reason == "failed_actions_present"
    assert any(event.event_type.value == "control_loop_paused" for event in run.events)
