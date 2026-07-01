from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from charlotte.agents.base import AgentExecutionResult, StructuredAgentRunner


@dataclass(slots=True)
class CTOArchitectureSubagentResult:
    report: dict[str, Any]
    execution: AgentExecutionResult


class CTOArchitectureSubagent:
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
    ) -> CTOArchitectureSubagentResult:
        execution = self.runner.execute(
            run_id=run_id,
            goal_id=goal_id,
            agent_role="cto_architecture_agent",
            work_session_id=work_session_id,
            workflow_action_id=workflow_action_id,
            context_pack_id=context_pack_id,
            contract_name="subagent_report",
            user_task=(
                "Prepare architecture options, technical risks, implementation constraints, and test concerns for the supervisor."
            ),
            additional_payload={
                "context_pack": context_pack_content,
                "initial_prompt": initial_prompt,
                "session_type": session_type,
            },
            supervisor_role="cto_supervisor",
        )
        return CTOArchitectureSubagentResult(report=execution.payload, execution=execution)
