from __future__ import annotations

from decimal import Decimal

from charlotte.metrics.collector import MetricsCollector
from charlotte.metrics.exports import MAX_EXPORT_ROWS, MAX_LIST_ITEMS
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    AgentSessionStatus,
    EventType,
    Goal,
    GoalPriority,
    GoalStatus,
    ModelCall,
    ModelCallStatus,
    Run,
    RunStatus,
    ToolCall,
    ToolCallStatus,
    ValidationStatus,
)


def _create_metrics_run(db_session, *, title: str, tokens: tuple[int, int], cost: str = "0.001") -> Run:
    agent = Agent(slug=f"project_director_{title.lower().replace(' ', '_')}", label="Project Director", role="project_director", is_active=True, config={})
    db_session.add(agent)
    db_session.flush()
    run = Run(
        title=title,
        initial_prompt="Creer un mini-SaaS observable pour les metrics Phase 09.",
        mode="goal_control_plane",
        status=RunStatus.COMPLETED,
        global_goal="Phase 09 metrics smoke",
        config={"phase": "09"},
        stop_reason="actions_drained",
    )
    db_session.add(run)
    db_session.flush()
    goal = Goal(
        run_id=run.id,
        title="Metrics goal",
        description="Goal",
        status=GoalStatus.VALIDATED,
        priority=GoalPriority.REQUIRED,
        owner_agent_id=agent.id,
        participants=["project_director"],
        validation_criteria={"done": True},
        blockers=[],
        created_by="test",
    )
    db_session.add(goal)
    db_session.flush()
    session = AgentSession(
        run_id=run.id,
        agent_id=agent.id,
        work_session_id=None,
        workflow_action_id=None,
        context_pack_id=None,
        status=AgentSessionStatus.COMPLETED,
        output_contract="project_director_brief",
        output_payload={"summary": "ok"},
        validation_status=ValidationStatus.VALID,
        validation_errors=[],
        repair_attempts=0,
    )
    db_session.add(session)
    db_session.flush()
    model_call = ModelCall(
        run_id=run.id,
        agent_session_id=session.id,
        provider="openrouter",
        model="openai/gpt-oss-120b",
        input_tokens=tokens[0],
        output_tokens=tokens[1],
        cost_estimate=Decimal(cost),
        latency_ms=1200,
        params={"response_cost": cost},
        status=ModelCallStatus.COMPLETED,
        response_text="ok",
    )
    tool_call = ToolCall(
        run_id=run.id,
        workflow_action_id=None,
        agent_session_id=session.id,
        capability_grant_id=None,
        sandbox_session_id=None,
        parent_tool_call_id=None,
        tool_name="repo.explore",
        input_summary="keys=target",
        input_payload={"target": "."},
        output_summary="repo explored",
        output_payload={"files": []},
        status=ToolCallStatus.COMPLETED,
        duration_ms=12,
    )
    db_session.add_all([model_call, tool_call])
    db_session.flush()
    EventStore(db_session).append_event(
        run_id=run.id,
        source_type="run",
        source_id=run.id,
        event_type=EventType.RUN_COMPLETED,
        summary="Run completed.",
        payload={"run_id": run.id, "goal_id": goal.id, "api_key": "must-redact"},
    )
    db_session.commit()
    return run


def test_metrics_snapshot_is_idempotent_and_excludes_audit_events(db_session) -> None:
    run = _create_metrics_run(db_session, title="Phase 09 A", tokens=(100, 50))
    collector = MetricsCollector(db_session, event_store=EventStore(db_session))

    first = collector.materialize_run_snapshot(run.id, emit_events=True)
    db_session.commit()
    second = collector.materialize_run_snapshot(run.id, emit_events=True)
    db_session.commit()

    assert first.snapshot.id == second.snapshot.id
    assert second.action == "reused"
    assert second.snapshot.scope_type == "run"
    assert second.snapshot.scope_id == run.id
    assert second.snapshot.source_hash
    assert second.snapshot.contract_version == "phase10.v1"
    assert second.snapshot.is_current is True
    assert second.snapshot.metrics["totals"]["total_tokens"] == 150
    assert second.snapshot.metrics["source_manifest"]["excluded_event_types"]


def test_metrics_scope_collectors_return_domain_metrics(db_session) -> None:
    run = _create_metrics_run(db_session, title="Phase 09 Scope", tokens=(100, 50))
    collector = MetricsCollector(db_session, event_store=EventStore(db_session))

    model_payload = collector.collect_scope(run.id, "model", "openai/gpt-oss-120b")
    tool_payload = collector.collect_scope(run.id, "tool", "repo.explore")
    second_brain_payload = collector.collect_scope(run.id, "second_brain", "run")
    context_payload = collector.collect_scope(run.id, "context", "run")

    assert model_payload.model_metrics["call_count"] == 1
    assert tool_payload.tool_metrics["call_count"] == 1
    assert "scope_aggregation_minimal" not in model_payload.warnings
    assert second_brain_payload.second_brain_metrics["update_count"] == 0
    assert context_payload.context_metrics["context_pack_count"] == 0


def test_phase09_api_metrics_exports_and_comparison_are_read_only(client, db_session) -> None:
    run_a = _create_metrics_run(db_session, title="Phase 09 A", tokens=(100, 50), cost="0.001")
    run_b = _create_metrics_run(db_session, title="Phase 09 B", tokens=(80, 40), cost="0.0005")
    collector = MetricsCollector(db_session, event_store=EventStore(db_session))
    collector.materialize_run_snapshot(run_a.id, emit_events=True)
    collector.materialize_run_snapshot(run_b.id, emit_events=True)
    db_session.commit()

    metrics_response = client.get(f"/runs/{run_a.id}/metrics")
    assert metrics_response.status_code == 200
    assert metrics_response.json()["metrics"]["totals"]["model_call_count"] == 1

    snapshots_response = client.get(f"/runs/{run_a.id}/metrics/snapshots")
    assert snapshots_response.status_code == 200
    assert snapshots_response.json()["metrics_snapshots"][0]["scope_type"] == "run"

    timeline_export = client.get(f"/runs/{run_a.id}/exports/timeline")
    assert timeline_export.status_code == 200
    assert {event["event_type"] for event in timeline_export.json()["events"]} == {"run_completed"}
    assert timeline_export.json()["events"][0]["payload"]["api_key"] == "[REDACTED]"

    metrics_export = client.get(f"/runs/{run_a.id}/exports/metrics-report")
    assert metrics_export.status_code == 200
    assert metrics_export.json()["schema_name"] == "metrics_report"
    assert metrics_export.json()["source_snapshot_id"] is not None
    assert metrics_export.json()["totals"]["input_tokens"] == 100
    assert metrics_export.json()["totals"]["total_tokens"] == 150

    decision_export = client.get(f"/runs/{run_a.id}/exports/decision-log")
    assert decision_export.status_code == 200
    assert decision_export.json()["schema_name"] == "decision_log"

    second_brain_export = client.get(f"/runs/{run_a.id}/exports/second-brain-candidates")
    assert second_brain_export.status_code == 200
    assert second_brain_export.json()["schema_name"] == "second_brain_candidates"

    compare_response = client.get("/runs/compare", params=[("run_ids", run_a.id), ("run_ids", run_b.id)])
    assert compare_response.status_code == 200
    assert compare_response.json()["schema_name"] == "run_comparison"
    assert len(compare_response.json()["rows"]) >= 2


def test_timeline_export_is_globally_bounded(client, db_session) -> None:
    run = _create_metrics_run(db_session, title="Phase 09 Bounded", tokens=(10, 10))
    event_store = EventStore(db_session)
    for index in range(MAX_EXPORT_ROWS + 3):
        event_store.append_event(
            run_id=run.id,
            source_type="test",
            source_id=str(index),
            event_type=EventType.RUN_COMPLETED,
            summary=f"bounded event {index}",
            payload={"index": index},
        )
    db_session.commit()

    response = client.get(f"/runs/{run.id}/exports/timeline")

    assert response.status_code == 200
    body = response.json()
    assert body["event_count"] == MAX_EXPORT_ROWS
    assert "events_truncated_to_1000" in body["warnings"]


def test_metrics_report_export_bounds_metric_sections(client, db_session) -> None:
    run = _create_metrics_run(db_session, title="Phase 09 Metrics Report Bounded", tokens=(10, 10))
    for index in range(MAX_LIST_ITEMS + 3):
        db_session.add(
            Goal(
                run_id=run.id,
                title=f"Bounded metric goal {index}",
                description="Goal",
                status=GoalStatus.VALIDATED,
                priority=GoalPriority.RECOMMENDED,
                owner_agent_id=None,
                participants=[],
                validation_criteria={},
                blockers=[],
                created_by="test",
            )
        )
    db_session.commit()

    response = client.get(f"/runs/{run.id}/exports/metrics-report")

    assert response.status_code == 200
    body = response.json()
    by_goal = body["goal_metrics"]["by_goal"]
    assert len(by_goal) == MAX_LIST_ITEMS + 1
    assert "truncated_items" in by_goal[-1]
    assert "goal_metrics.by_goal_truncated_to_120_items" in body["warnings"]
