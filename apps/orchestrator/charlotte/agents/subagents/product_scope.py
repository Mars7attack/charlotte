from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from charlotte.agents.base import AgentExecutionResult, StructuredAgentRunner


@dataclass(slots=True)
class ProductScopeSubagentResult:
    report: dict[str, Any]
    execution: AgentExecutionResult


class ProductScopeSubagent:
    def __init__(self, runner: StructuredAgentRunner) -> None:
        self.runner = runner

    def run(
        self,
        *,
        run_id: str,
        goal_id: str,
        work_session_id: str,
        workflow_action_id: str | None,
        context_pack_id: str,
        context_pack_content: str,
        initial_prompt: str,
        session_type: str,
    ) -> ProductScopeSubagentResult:
        execution = self.runner.execute(
            run_id=run_id,
            goal_id=goal_id,
            agent_role="product_scope_agent",
            work_session_id=work_session_id,
            workflow_action_id=workflow_action_id,
            context_pack_id=context_pack_id,
            contract_name="subagent_report",
            user_task=(
                "Extract user problem framing, MVP scope boundaries, non-goals, and product risks for the supervisor."
            ),
            additional_payload={
                "context_pack": context_pack_content,
                "initial_prompt": initial_prompt,
                "session_type": session_type,
            },
            supervisor_role="product_supervisor",
        )
        return ProductScopeSubagentResult(report=execution.payload, execution=execution)
