from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from charlotte.agents.base import AgentExecutionResult, StructuredAgentRunner


@dataclass(slots=True)
class ReviewSupervisorResult:
    report: dict[str, Any]
    execution: AgentExecutionResult


class ReviewSupervisorAgent:
    def __init__(self, runner: StructuredAgentRunner) -> None:
        self.runner = runner

    def run(
        self,
        *,
        run_id: str,
        goal_id: str,
        workflow_action_id: str | None,
        context_pack_id: str,
        context_pack_content: str,
        review_inputs: dict[str, Any],
    ) -> ReviewSupervisorResult:
        execution = self.runner.execute(
            run_id=run_id,
            goal_id=goal_id,
            agent_role="review_supervisor",
            work_session_id=None,
            workflow_action_id=workflow_action_id,
            context_pack_id=context_pack_id,
            contract_name="review_report",
            user_task=(
                "Review the latest Product and CTO rollups, identify contradictions, risks, missing elements, "
                "and provide an overall signal with a concise rationale."
            ),
            additional_payload={
                "context_pack": context_pack_content,
                "review_inputs": review_inputs,
            },
        )
        return ReviewSupervisorResult(report=execution.payload, execution=execution)
