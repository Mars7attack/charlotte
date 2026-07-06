from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from charlotte.agents.base import AgentExecutionResult, StructuredAgentRunner
from charlotte.contracts.decisions import DecisionPacket


@dataclass(slots=True)
class MarketingSupervisorResult:
    report: dict[str, Any]
    decision_packets: list[DecisionPacket]
    execution: AgentExecutionResult


class MarketingSupervisorAgent:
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
        session_type: str,
    ) -> MarketingSupervisorResult:
        execution = self.runner.execute(
            run_id=run_id,
            goal_id=goal_id,
            agent_role="marketing_supervisor",
            work_session_id=work_session_id,
            workflow_action_id=workflow_action_id,
            context_pack_id=context_pack_id,
            contract_name="supervisor_rollup_report",
            user_task=(
                "Analyze target segments, positioning, promise, messaging, acquisition ideas, "
                "and explicitly mark unsupported market claims as assumptions or open questions."
            ),
            additional_payload={
                "initial_prompt": initial_prompt,
                "context_pack": context_pack_content,
                "session_type": session_type,
            },
        )
        decision_packets = [
            DecisionPacket.model_validate(item)
            for item in execution.payload.get("decisions_proposed", [])
        ]
        return MarketingSupervisorResult(
            report=execution.payload,
            decision_packets=decision_packets,
            execution=execution,
        )
