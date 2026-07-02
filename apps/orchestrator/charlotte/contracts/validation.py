from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from charlotte.arbitration.contracts import ArbitrationResult
from charlotte.artifacts.contracts import ARTIFACT_CONTRACT_MODEL_REGISTRY, ARTIFACT_CONTRACT_SCHEMA_FILES
from charlotte.contracts.decisions import DecisionPacket
from charlotte.contracts.reports import ReviewReport, SubagentReport, SupervisorRollupReport
from charlotte.discussions.protocols import DiscussionRoundRecord, DiscussionSummary
from charlotte.review.contracts import ArtifactRevisionRequest, QualitySignal


CONTRACT_MODEL_REGISTRY: dict[str, type[BaseModel]] = {
    "subagent_report": SubagentReport,
    "supervisor_rollup_report": SupervisorRollupReport,
    "decision_packet": DecisionPacket,
    "review_report": ReviewReport,
    "discussion_round": DiscussionRoundRecord,
    "discussion_summary": DiscussionSummary,
    "arbitration_result": ArbitrationResult,
    "artifact_revision_request": ArtifactRevisionRequest,
    "quality_signal": QualitySignal,
    **ARTIFACT_CONTRACT_MODEL_REGISTRY,
}

CONTRACT_SCHEMA_FILES: dict[str, str] = {
    "subagent_report": "subagent_report.schema.json",
    "supervisor_rollup_report": "supervisor_rollup_report.schema.json",
    "decision_packet": "decision_packet.schema.json",
    "review_report": "review_report.schema.json",
    "discussion_round": "discussion_round.schema.json",
    "discussion_summary": "discussion_summary.schema.json",
    "arbitration_result": "arbitration_result.schema.json",
    "artifact_revision_request": "artifact_revision_request.schema.json",
    "quality_signal": "quality_signal.schema.json",
    **ARTIFACT_CONTRACT_SCHEMA_FILES,
}


@dataclass(slots=True)
class OutputValidationResult:
    contract_name: str
    valid: bool
    model: BaseModel | None
    payload: dict[str, Any] | None
    errors: list[dict[str, Any]]
    raw_payload: Any = None


class OutputContractValidator:
    def __init__(self) -> None:
        self.contract_models = CONTRACT_MODEL_REGISTRY

    def supported_contracts(self) -> list[str]:
        return sorted(self.contract_models)

    def validate(self, *, contract_name: str, raw_output: str) -> OutputValidationResult:
        model_cls = self.contract_models.get(contract_name)
        if model_cls is None:
            raise RuntimeError(f"Unknown output contract: {contract_name}")

        try:
            payload = self._parse_json(raw_output)
        except ValueError as exc:
            return OutputValidationResult(
                contract_name=contract_name,
                valid=False,
                model=None,
                payload=None,
                errors=[{"type": "json_parse_error", "message": str(exc)}],
                raw_payload=raw_output,
            )

        try:
            model = model_cls.model_validate(payload)
        except ValidationError as exc:
            return OutputValidationResult(
                contract_name=contract_name,
                valid=False,
                model=None,
                payload=None,
                errors=exc.errors(include_url=False),
                raw_payload=payload,
            )

        return OutputValidationResult(
            contract_name=contract_name,
            valid=True,
            model=model,
            payload=model.model_dump(mode="json"),
            errors=[],
            raw_payload=payload,
        )

    def schema_for_contract(self, contract_name: str) -> dict[str, Any]:
        model_cls = self.contract_models.get(contract_name)
        if model_cls is None:
            raise RuntimeError(f"Unknown output contract: {contract_name}")
        return model_cls.model_json_schema()

    def schema_as_json(self, contract_name: str) -> str:
        return json.dumps(self.schema_for_contract(contract_name), ensure_ascii=True, indent=2, sort_keys=True)

    def response_format_for_contract(self, contract_name: str) -> dict[str, Any]:
        return {
            "type": "json_schema",
            "json_schema": {
                "name": contract_name,
                "strict": True,
                "schema": self.schema_for_contract(contract_name),
            },
        }

    def exportable_schemas(self) -> dict[str, dict[str, Any]]:
        return {
            CONTRACT_SCHEMA_FILES[contract_name]: self.schema_for_contract(contract_name)
            for contract_name in sorted(CONTRACT_SCHEMA_FILES)
        }

    def salvage_text_output(
        self,
        *,
        contract_name: str,
        agent_role: str,
        task: str,
        raw_output: str,
    ) -> OutputValidationResult | None:
        content = self._normalize_text(raw_output)

        if contract_name == "subagent_report":
            if not content:
                content = (
                    f"{agent_role} could not produce a usable raw output. "
                    f"Preserve the requested scope conservatively from the task: {task}"
                )
            payload: dict[str, Any] = {
                "agent": agent_role,
                "task": task,
                "summary": content[:3000],
                "findings": [],
                "recommendations": [],
                "decisions_proposed": [],
                "risks": [],
                "blockers": [],
                "artifacts_created": [],
                "evidence": [],
                "second_brain_candidates": [],
            }
        elif contract_name == "supervisor_rollup_report":
            if not content:
                content = (
                    f"{agent_role} could not produce a usable raw output. "
                    "Supervisor synthesis must remain conservative until a stronger signal is available."
                )
            payload = {
                "supervisor": agent_role,
                "phase": "Phase 03",
                "subagents_used": [],
                "synthesis": content[:4000],
                "validated_findings": [],
                "decisions_proposed": [],
                "decisions_to_arbitrate": [],
                "risks": [],
                "blockers": [],
                "open_questions": [],
                "artifacts_created": [],
                "second_brain_candidates": [],
                "recommended_next_action": "review_task",
            }
        elif contract_name == "review_report":
            if not content:
                content = (
                    f"{agent_role} could not produce a usable raw output. "
                    "The review should stay conservative and request manual follow-up."
                )
            payload = {
                "review_kind": "fallback_review",
                "reviewed_sources": [],
                "contradictions": [],
                "risks": [],
                "missing_elements": [],
                "quality_signals": [
                    {
                        "schema_name": "quality_signal",
                        "schema_version": "phase05.v1",
                        "contract_version": "1.0",
                        "signal": "minor_issues",
                        "severity": "medium",
                        "summary": "Fallback review output was reconstructed conservatively.",
                        "source_refs": [],
                    }
                ],
                "dimensions": [],
                "overall_signal": "minor_issues",
                "rationale": content[:3000],
                "recommended_iterations": [],
                "needs_discussion": False,
                "needs_arbitration": False,
                "artifact_revision_requests": [],
                "decision_questions": [],
                "final_recommendation": "Review manually based on the synthesized report.",
            }
        elif contract_name == "discussion_round":
            payload = {
                "round_number": 1,
                "round_type": "position",
                "objective": task[:800] or "Summarize the discussion objective conservatively.",
                "participants": ["project_director"],
                "messages": [
                    {
                        "participant": agent_role,
                        "stance": "conservative",
                        "message": content[:1600] or "Unable to recover a richer discussion round.",
                        "source_refs": [],
                    }
                ],
                "agreements": [],
                "disagreements": [],
                "open_questions": [],
                "recommendation": "Escalate manually if the discussion cannot be reconstructed cleanly.",
                "arbitration_required": False,
                "artifact_revision_recommended": False,
                "source_refs": [],
            }
        elif contract_name == "discussion_summary":
            payload = {
                "objective": task[:800] or "Summarize the discussion conservatively.",
                "participants": ["project_director"],
                "rounds_completed": 1,
                "positions": {"project_director": content[:800] or "Manual follow-up required."},
                "agreements": [],
                "disagreements": [],
                "open_questions": [],
                "decisions_recommended": [],
                "arbitration_required": False,
                "artifact_revision_recommended": False,
                "artifact_revision_requests": [],
                "source_refs": [],
            }
        elif contract_name == "arbitration_result":
            payload = {
                "decision_question": task[:1200] or "Resolve the pending arbitration conservatively.",
                "context_sources": [],
                "selected_option": "manual_follow_up",
                "rationale": content[:3000] or "Provider output could not be repaired; keep the arbitration open for human review.",
                "alternatives_considered": [],
                "risks": [],
                "decision_updates": [],
                "goal_updates_requested": [],
                "artifact_revision_requests": [],
                "requires_user_input": True,
            }
        elif contract_name == "artifact_revision_request":
            payload = {
                "target_artifact_key": "unknown_artifact",
                "target_artifact_id": None,
                "source_artifact_version_id": None,
                "requested_changes": [content[:200] or "Clarify the latest review findings."],
                "reason": "Fallback artifact revision request.",
                "severity": "medium",
                "related_decision_ids": [],
                "source_refs": [],
            }
        elif contract_name == "quality_signal":
            payload = {
                "signal": "minor_issues",
                "severity": "medium",
                "summary": content[:600] or "Fallback quality signal.",
                "source_refs": [],
            }
        else:
            return None

        try:
            model_cls = self.contract_models[contract_name]
            model = model_cls.model_validate(payload)
        except ValidationError as exc:
            return OutputValidationResult(
                contract_name=contract_name,
                valid=False,
                model=None,
                payload=None,
                errors=exc.errors(include_url=False),
                raw_payload=payload,
            )
        return OutputValidationResult(
            contract_name=contract_name,
            valid=True,
            model=model,
            payload=model.model_dump(mode="json"),
            errors=[],
            raw_payload=payload,
        )

    def _parse_json(self, raw_output: str) -> Any:
        content = raw_output.strip()
        if content.startswith("```"):
            lines = content.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            content = "\n".join(lines).strip()
        if not content:
            raise ValueError("Empty output cannot be parsed as JSON.")
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            extracted = self._extract_first_json_object(content)
            if extracted is None:
                raise
            return json.loads(extracted)

    def _extract_first_json_object(self, content: str) -> str | None:
        start = content.find("{")
        if start == -1:
            return None
        depth = 0
        in_string = False
        escape = False
        for index in range(start, len(content)):
            char = content[index]
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
                continue
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return content[start : index + 1]
        return None

    def _normalize_text(self, raw_output: str) -> str:
        content = " ".join(raw_output.split())
        if content.lower() in {"none", "null", "<pad>", "<pad><pad>"}:
            return ""
        return content.strip()
