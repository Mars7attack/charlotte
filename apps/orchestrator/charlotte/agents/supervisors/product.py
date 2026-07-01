from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from charlotte.agents.base import AgentExecutionResult, StructuredAgentRunner
from charlotte.contracts.decisions import DecisionPacket


@dataclass(slots=True)
class ProductSupervisorResult:
    report: dict[str, Any]
    decision_packets: list[DecisionPacket]
    execution: AgentExecutionResult


class ProductSupervisorAgent:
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
        initial_prompt: str,
        context_pack_content: str,
        subagent_report: dict[str, Any] | None,
        session_type: str,
    ) -> ProductSupervisorResult:
        execution = self.runner.execute(
            run_id=run_id,
            goal_id=goal_id,
            agent_role="product_supervisor",
            work_session_id=work_session_id,
            workflow_action_id=workflow_action_id,
            context_pack_id=context_pack_id,
            contract_name="supervisor_rollup_report",
            user_task=(
                "Analyze the product problem, target user, value proposition, MVP scope, non-goals, "
                "risks, and recommend a next action."
            ),
            additional_payload={
                "initial_prompt": initial_prompt,
                "context_pack": context_pack_content,
                "subagent_report": subagent_report,
                "session_type": session_type,
            },
        )
        decision_packets = [
            DecisionPacket.model_validate(item)
            for item in execution.payload.get("decisions_proposed", [])
        ]
        return ProductSupervisorResult(
            report=execution.payload,
            decision_packets=decision_packets,
            execution=execution,
        )
