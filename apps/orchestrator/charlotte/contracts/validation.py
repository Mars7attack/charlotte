from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from charlotte.contracts.decisions import DecisionPacket
from charlotte.contracts.reports import ReviewReport, SubagentReport, SupervisorRollupReport


CONTRACT_MODEL_REGISTRY: dict[str, type[BaseModel]] = {
    "subagent_report": SubagentReport,
    "supervisor_rollup_report": SupervisorRollupReport,
    "decision_packet": DecisionPacket,
    "review_report": ReviewReport,
}

CONTRACT_SCHEMA_FILES: dict[str, str] = {
    "subagent_report": "subagent_report.schema.json",
    "supervisor_rollup_report": "supervisor_rollup_report.schema.json",
    "decision_packet": "decision_packet.schema.json",
    "review_report": "review_report.schema.json",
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
        if not content:
            return None

        if contract_name == "subagent_report":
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
            payload = {
                "contradictions": [],
                "risks": [],
                "missing_elements": [],
                "overall_signal": "risk",
                "rationale": content[:2500],
                "recommended_iterations": [],
                "final_recommendation": "Review manually based on the synthesized report.",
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
