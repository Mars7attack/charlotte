from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from charlotte.persistence.models import EventType, RepoTask
from charlotte.repo.explorer import RepoExplorer
from charlotte.repo.reports import build_repo_exploration_report
from charlotte.tools.registry import ToolRegistry, ToolSpec
from charlotte.tools.tool_context import ToolContext


def register_repo_tools(registry: ToolRegistry) -> None:
    registry.register(
        ToolSpec(
            name="repo.explore",
            input_schema={"type": "object"},
            output_contract="repo_exploration_report",
            required_capabilities=["read_repo", "get_state_digest", "get_recent_events"],
            timeout_ms=30_000,
            preset="repo_review",
            executor=repo_explore,
        )
    )


def repo_explore(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    started_at = datetime.now(UTC)
    target = str(payload.get("target") or ".")
    source_refs = [item for item in payload.get("source_refs", []) if isinstance(item, dict)]
    repo_task = RepoTask(
        run_id=context.run_id,
        workflow_action_id=context.workflow_action_id,
        agent_session_id=context.agent_session_id,
        target_type=str(payload.get("target_type") or "local_repo"),
        target_ref=target,
        status="running",
        input_payload=payload,
        files_inspected=[],
        started_at=started_at,
    )
    context.session.add(repo_task)
    context.session.flush()
    context.event_store.append_event(
        run_id=context.run_id,
        source_type="repo_task",
        source_id=repo_task.id,
        event_type=EventType.REPO_EXPLORATION_STARTED,
        summary="Repo exploration started.",
        payload={"repo_task_id": repo_task.id, "target": target, "workflow_action_id": context.workflow_action_id},
    )
    explorer = RepoExplorer(context.settings.repo_root)
    report = build_repo_exploration_report(
        explorer=explorer,
        target=target,
        source_refs=source_refs,
        query=str(payload.get("query") or "") or None,
        include_diff=bool(payload.get("include_diff", True)),
    )
    if context.context_broker is not None:
        report["second_brain_context"] = context.context_broker.second_brain.search(
            " ".join(["repo", target, str(payload.get("query") or "")]).strip(),
            limit=3,
            note_types={"invariant", "pattern", "system"},
        )
    repo_task.status = "completed"
    repo_task.report_payload = report
    repo_task.files_inspected = report["files_inspected"]
    repo_task.diff_summary = report.get("diff_summary")
    repo_task.ended_at = datetime.now(UTC)
    context.event_store.append_event(
        run_id=context.run_id,
        source_type="repo_task",
        source_id=repo_task.id,
        event_type=EventType.REPO_EXPLORATION_COMPLETED,
        summary="Repo exploration completed.",
        payload={
            "repo_task_id": repo_task.id,
            "files_inspected_count": len(repo_task.files_inspected),
            "risk_count": len(report.get("risks", [])),
            "workflow_action_id": context.workflow_action_id,
        },
    )
    return {
        "status": "completed",
        "summary": "repo exploration completed",
        "repo_task_id": repo_task.id,
        "report": report,
        "files_inspected": repo_task.files_inspected,
        "diff_summary": repo_task.diff_summary,
    }
