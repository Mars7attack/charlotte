from __future__ import annotations

from typing import Any

from charlotte.prototypes.task import PrototypeTaskRunner
from charlotte.tools.registry import ToolRegistry, ToolSpec
from charlotte.tools.tool_context import ToolContext


def register_prototype_tools(registry: ToolRegistry) -> None:
    registry.register(
        ToolSpec(
            name="prototype.run",
            input_schema={"type": "object"},
            output_contract="prototype_report",
            required_capabilities=["write_workspace", "read_artifacts", "run_tests"],
            timeout_ms=120_000,
            preset="prototype",
            executor=run_prototype,
        )
    )


def run_prototype(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    runner = PrototypeTaskRunner(session=context.session, settings=context.settings, event_store=context.event_store)
    return runner.run(
        run_id=context.run_id,
        workflow_action_id=context.workflow_action_id,
        agent_session_id=context.agent_session_id,
        goal_id=context.goal_id,
        payload={**payload, "capabilities": list(context.granted_capabilities)},
    )
