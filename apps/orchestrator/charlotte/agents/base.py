from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.agents.registry import AgentDefinition, AgentRegistry
from charlotte.config.settings import Settings
from charlotte.contracts.validation import OutputContractValidator, OutputValidationResult
from charlotte.llm.model_router import ModelRouter
from charlotte.llm.openrouter import OpenRouterProviderError
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    AgentSessionStatus,
    EventType,
    ValidationStatus,
)


@dataclass(slots=True)
class AgentExecutionResult:
    agent_session: AgentSession
    payload: dict[str, Any]
    validation_status: str
    repair_attempts: int
    model_call_ids: list[str]


class StructuredAgentRunner:
    def __init__(
        self,
        *,
        session: Session,
        settings: Settings,
        registry: AgentRegistry,
        event_store: EventStore,
        model_router: ModelRouter,
        validator: OutputContractValidator,
    ) -> None:
        self.session = session
        self.settings = settings
        self.registry = registry
        self.event_store = event_store
        self.model_router = model_router
        self.validator = validator

    def execute(
        self,
        *,
        run_id: str,
        goal_id: str,
        agent_role: str,
        work_session_id: str | None,
        workflow_action_id: str | None,
        context_pack_id: str,
        contract_name: str,
        user_task: str,
        additional_payload: dict[str, Any] | None = None,
        supervisor_role: str | None = None,
    ) -> AgentExecutionResult:
        definition = self.registry.require_active(agent_role)
        if definition.output_contract and definition.output_contract != contract_name:
            raise RuntimeError(
                f"Agent {agent_role} expects output contract {definition.output_contract}, got {contract_name}."
            )
        if definition.agent_type == "subagent":
            if supervisor_role is None:
                raise RuntimeError(f"Subagent {agent_role} requires a supervisor role.")
            session_type = additional_payload.get("session_type") if additional_payload else None
            self.registry.require_subagent_permission(
                supervisor_role=supervisor_role,
                subagent_role=agent_role,
                session_type=str(session_type or ""),
            )

        agent_record = self._require_agent_record(agent_role)
        prompt_path = definition.prompt_file(self.settings.repo_root)
        system_prompt = prompt_path.read_text(encoding="utf-8")
        schema_json = self.validator.schema_as_json(contract_name)

        agent_session = AgentSession(
            run_id=run_id,
            agent_id=agent_record.id,
            work_session_id=work_session_id,
            context_pack_id=context_pack_id,
            status=AgentSessionStatus.RUNNING,
            started_at=self._now(),
            output_contract=contract_name,
            validation_status=None,
            validation_errors=None,
            output_payload=None,
            repair_attempts=0,
        )
        self.session.add(agent_session)
        self.session.flush()
        self.event_store.append_event(
            run_id=run_id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_STARTED,
            summary=f"Agent session started for {agent_role}.",
            payload={
                "run_id": run_id,
                "goal_id": goal_id,
                "workflow_action_id": workflow_action_id,
                "work_session_id": work_session_id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack_id,
                "agent_id": agent_record.id,
                "role": agent_role,
                "output_contract": contract_name,
            },
        )

        additional_block = json.dumps(additional_payload or {}, ensure_ascii=True, indent=2, sort_keys=True)
        response_format = self.validator.response_format_for_contract(contract_name)
        plugins = [{"id": "response-healing"}]
        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"Contract schema:\n{schema_json}\n\n"
                    f"Task:\n{user_task}\n\n"
                    f"Additional payload:\n{additional_block}\n\n"
                    "Return only valid JSON matching the contract."
                ),
            },
        ]

        model_call_ids: list[str] = []
        try:
            response = self.model_router.chat_for_agent(
                run_id=run_id,
                goal_id=goal_id,
                workflow_action_id=workflow_action_id,
                work_session_id=work_session_id,
                context_pack_id=context_pack_id,
                agent_id=agent_record.id,
                agent_session_id=agent_session.id,
                role=agent_role,
                messages=messages,
                response_format=response_format,
                plugins=plugins,
                structured_outputs=True,
            )
            model_call_ids.append(response.model_call_id)
            raw_output = response.content
            validation = self.validator.validate(contract_name=contract_name, raw_output=response.content)
            if not validation.valid:
                try:
                    validation = self._attempt_repair(
                        definition=definition,
                        agent_record=agent_record,
                        run_id=run_id,
                        goal_id=goal_id,
                        workflow_action_id=workflow_action_id,
                        work_session_id=work_session_id,
                        context_pack_id=context_pack_id,
                        contract_name=contract_name,
                        invalid_output=response.content,
                        validation=validation,
                        model_call_ids=model_call_ids,
                        agent_session=agent_session,
                    )
                except OpenRouterProviderError:
                    salvaged = self.validator.salvage_text_output(
                        contract_name=contract_name,
                        agent_role=agent_role,
                        task=user_task,
                        raw_output=raw_output,
                    )
                    if salvaged is not None and salvaged.valid and salvaged.payload is not None:
                        validation = salvaged
                    else:
                        raise
                if not validation.valid or validation.payload is None:
                    salvaged = self.validator.salvage_text_output(
                        contract_name=contract_name,
                        agent_role=agent_role,
                        task=user_task,
                        raw_output=raw_output,
                    )
                    if salvaged is not None and salvaged.valid and salvaged.payload is not None:
                        validation = salvaged
            if not validation.valid or validation.payload is None:
                self._mark_failed_validation(
                    agent_session=agent_session,
                    run_id=run_id,
                    goal_id=goal_id,
                    workflow_action_id=workflow_action_id,
                    work_session_id=work_session_id,
                    context_pack_id=context_pack_id,
                    agent_id=agent_record.id,
                    role=agent_role,
                    validation=validation,
                )
                raise RuntimeError(f"Agent {agent_role} produced an invalid {contract_name}.")
        except OpenRouterProviderError as exc:
            self._mark_failed_session(
                agent_session=agent_session,
                run_id=run_id,
                goal_id=goal_id,
                workflow_action_id=workflow_action_id,
                work_session_id=work_session_id,
                context_pack_id=context_pack_id,
                agent_id=agent_record.id,
                role=agent_role,
                error_payload=exc.payload,
            )
            raise
        except Exception as exc:
            if agent_session.status != AgentSessionStatus.FAILED:
                self._mark_failed_session(
                    agent_session=agent_session,
                    run_id=run_id,
                    goal_id=goal_id,
                    workflow_action_id=workflow_action_id,
                    work_session_id=work_session_id,
                    context_pack_id=context_pack_id,
                    agent_id=agent_record.id,
                    role=agent_role,
                    error_payload={"message": str(exc), "error_type": exc.__class__.__name__},
                )
            raise

        agent_session.status = AgentSessionStatus.COMPLETED
        agent_session.completed_at = self._now()
        agent_session.summary = self._derive_summary(validation.payload)
        agent_session.output_payload = validation.payload
        agent_session.validation_status = ValidationStatus.VALID
        agent_session.validation_errors = []
        self.event_store.append_event(
            run_id=run_id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_OUTPUT_VALIDATED,
            summary=f"{contract_name} validated for {agent_role}.",
            payload={
                "run_id": run_id,
                "goal_id": goal_id,
                "workflow_action_id": workflow_action_id,
                "work_session_id": work_session_id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack_id,
                "agent_id": agent_record.id,
                "role": agent_role,
                "output_contract": contract_name,
                "repair_attempts": agent_session.repair_attempts,
                "salvaged_from_text": bool(
                    isinstance(validation.raw_payload, dict) and validation.raw_payload.get("summary") == validation.payload.get("summary")
                ),
            },
        )
        created_event_type = self._created_event_type(contract_name)
        if created_event_type is not None:
            self.event_store.append_event(
                run_id=run_id,
                source_type="agent_session",
                source_id=agent_session.id,
                event_type=created_event_type,
                summary=f"{contract_name} created by {agent_role}.",
                payload={
                    "run_id": run_id,
                    "goal_id": goal_id,
                    "workflow_action_id": workflow_action_id,
                    "work_session_id": work_session_id,
                    "agent_session_id": agent_session.id,
                    "context_pack_id": context_pack_id,
                    "agent_id": agent_record.id,
                    "role": agent_role,
                },
            )
        self.event_store.append_event(
            run_id=run_id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_COMPLETED,
            summary=f"Agent session completed for {agent_role}.",
            payload={
                "run_id": run_id,
                "goal_id": goal_id,
                "workflow_action_id": workflow_action_id,
                "work_session_id": work_session_id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack_id,
                "agent_id": agent_record.id,
                "role": agent_role,
                "output_contract": contract_name,
            },
        )
        return AgentExecutionResult(
            agent_session=agent_session,
            payload=validation.payload,
            validation_status=ValidationStatus.VALID.value,
            repair_attempts=agent_session.repair_attempts,
            model_call_ids=model_call_ids,
        )

    def _attempt_repair(
        self,
        *,
        definition: AgentDefinition,
        agent_record: Agent,
        run_id: str,
        goal_id: str,
        workflow_action_id: str | None,
        work_session_id: str | None,
        context_pack_id: str,
        contract_name: str,
        invalid_output: str,
        validation: OutputValidationResult,
        model_call_ids: list[str],
        agent_session: AgentSession,
    ) -> OutputValidationResult:
        agent_session.repair_attempts += 1
        repair_messages = [
            {
                "role": "system",
                "content": (
                    "Repair the following output into strict JSON only. "
                    "Do not add commentary. Preserve the original meaning when possible."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Contract schema:\n{self.validator.schema_as_json(contract_name)}\n\n"
                    f"Validation errors:\n{json.dumps(validation.errors, ensure_ascii=True, indent=2)}\n\n"
                    f"Invalid output:\n{invalid_output}"
                ),
            },
        ]
        route = self.settings.models_config.get("routes", {}).get(definition.role, {})
        fallback_model = str(route.get("fallback") or route.get("fallback_model") or "").strip() or None
        primary_model = str(route.get("primary") or route.get("primary_model") or "").strip() or None
        if primary_model == "openrouter/free":
            fallback_model = None
        response = self.model_router.chat_for_agent(
            run_id=run_id,
            goal_id=goal_id,
            workflow_action_id=workflow_action_id,
            work_session_id=work_session_id,
            context_pack_id=context_pack_id,
            agent_id=agent_record.id,
            agent_session_id=agent_session.id,
            role=definition.role,
            messages=repair_messages,
            response_format=self.validator.response_format_for_contract(contract_name),
            plugins=[{"id": "response-healing"}],
            structured_outputs=True,
            force_primary_model=fallback_model,
            force_fallback_model=None,
            force_allow_fallback=False if fallback_model else None,
        )
        model_call_ids.append(response.model_call_id)
        return self.validator.validate(contract_name=contract_name, raw_output=response.content)

    def _mark_failed_validation(
        self,
        *,
        agent_session: AgentSession,
        run_id: str,
        goal_id: str,
        workflow_action_id: str | None,
        work_session_id: str | None,
        context_pack_id: str,
        agent_id: str,
        role: str,
        validation: OutputValidationResult,
    ) -> None:
        agent_session.status = AgentSessionStatus.FAILED
        agent_session.completed_at = self._now()
        agent_session.validation_status = ValidationStatus.INVALID
        agent_session.validation_errors = validation.errors
        agent_session.output_payload = validation.raw_payload if isinstance(validation.raw_payload, dict) else None
        agent_session.summary = f"Invalid {validation.contract_name} output."
        self.event_store.append_event(
            run_id=run_id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_OUTPUT_VALIDATION_FAILED,
            summary=f"{validation.contract_name} validation failed for {role}.",
            payload={
                "run_id": run_id,
                "goal_id": goal_id,
                "workflow_action_id": workflow_action_id,
                "work_session_id": work_session_id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack_id,
                "agent_id": agent_id,
                "role": role,
                "output_contract": validation.contract_name,
                "validation_errors": validation.errors,
                "repair_attempts": agent_session.repair_attempts,
            },
        )
        self.event_store.append_event(
            run_id=run_id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_FAILED,
            summary=f"Agent session failed for {role}.",
            payload={
                "run_id": run_id,
                "goal_id": goal_id,
                "workflow_action_id": workflow_action_id,
                "work_session_id": work_session_id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack_id,
                "agent_id": agent_id,
                "role": role,
                "error": "output_validation_failed",
            },
        )

    def _mark_failed_session(
        self,
        *,
        agent_session: AgentSession,
        run_id: str,
        goal_id: str,
        workflow_action_id: str | None,
        work_session_id: str | None,
        context_pack_id: str,
        agent_id: str,
        role: str,
        error_payload: dict[str, Any],
    ) -> None:
        agent_session.status = AgentSessionStatus.FAILED
        agent_session.completed_at = self._now()
        agent_session.summary = str(error_payload.get("message") or error_payload)
        self.event_store.append_event(
            run_id=run_id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_FAILED,
            summary=f"Agent session failed for {role}.",
            payload={
                "run_id": run_id,
                "goal_id": goal_id,
                "workflow_action_id": workflow_action_id,
                "work_session_id": work_session_id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack_id,
                "agent_id": agent_id,
                "role": role,
                "error": error_payload,
            },
        )

    def _require_agent_record(self, role: str) -> Agent:
        agent = self.session.scalar(select(Agent).where(Agent.slug == role))
        if agent is None:
            raise RuntimeError(f"Agent record for {role} was not synchronized.")
        return agent

    def _created_event_type(self, contract_name: str) -> EventType | None:
        return {
            "subagent_report": EventType.SUBAGENT_REPORT_CREATED,
            "supervisor_rollup_report": EventType.SUPERVISOR_ROLLUP_CREATED,
            "review_report": EventType.REVIEW_REPORT_CREATED,
        }.get(contract_name)

    def _derive_summary(self, payload: dict[str, Any]) -> str:
        for key in ("summary", "synthesis", "final_recommendation", "rationale"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()[:1000]
        return "Structured output validated."

    def _now(self):
        from datetime import UTC, datetime

        return datetime.now(UTC)
