from __future__ import annotations

from charlotte.config.settings import get_settings
from charlotte.graph.bootstrap_observable_run import build_bootstrap_observable_run_graph
from charlotte.graph.nodes import BootstrapObservableNodes
from charlotte.llm.openrouter import ChatCompletionResult
from charlotte.persistence.models import Goal, GoalPriority, GoalStatus, Run, RunStatus


def test_bootstrap_graph_runs_end_to_end_with_mocked_llm(db_session, monkeypatch) -> None:
    settings = get_settings()

    def fake_chat_completion(self, **_: object) -> ChatCompletionResult:
        return ChatCompletionResult(
            model="openai/gpt-4.1-mini",
            content="Summary\n\nCandidate Sub-goals\n- One\n- Two\n- Three\n\nRisk\n- Main risk",
            input_tokens=100,
            output_tokens=40,
            latency_ms=200,
            payload={},
        )

    monkeypatch.setattr("charlotte.llm.openrouter.OpenRouterClient.chat_completion", fake_chat_completion)

    run = Run(
        title="Smoke Charlotte",
        initial_prompt="Creer un mini-SaaS pour transformer des cours.",
        mode="lab",
        status=RunStatus.CREATED,
        global_goal="Bootstrap observable run",
        config={},
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Bootstrap observable run",
        description="Goal",
        status=GoalStatus.NOT_STARTED,
        priority=GoalPriority.HIGH,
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
