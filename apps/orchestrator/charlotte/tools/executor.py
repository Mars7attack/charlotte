from __future__ import annotations

from datetime import UTC, datetime
from dataclasses import replace
from time import perf_counter
from typing import Any

from charlotte.persistence.models import CapabilityGrant, CapabilityGrantStatus, EventType, ToolCall, ToolCallStatus, WorkflowAction
from charlotte.sandbox.capabilities import CapabilityPolicy
from charlotte.tools.registry import ToolRegistry
from charlotte.tools.tool_context import ToolContext


def now_utc() -> datetime:
    return datetime.now(UTC)


class ToolExecutor:
    def __init__(self, registry: ToolRegistry, policy: CapabilityPolicy | None = None) -> None:
        self.registry = registry
        self.policy = policy or CapabilityPolicy()

    def execute(
        self,
        *,
        tool_name: str,
        context: ToolContext,
        input_payload: dict[str, Any],
        requested_capabilities: list[str] | None = None,
        reason: str,
    ) -> dict[str, Any]:
        spec = self.registry.get(tool_name)
        capabilities = list(requested_capabilities or spec.required_capabilities)
        grant_decision = self.policy.resolve(
            action_type=_action_type_from_context(context),
            agent_role=context.agent_role,
            requested_capabilities=capabilities,
            preset=spec.preset,
            reason=reason,
            run_config=context.run_config,
        )
        grant = CapabilityGrant(
            run_id=context.run_id,
            agent_session_id=context.agent_session_id,
            workflow_action_id=context.workflow_action_id,
            requested_capabilities=grant_decision.requested,
            granted_capabilities=grant_decision.granted,
            denied_capabilities=grant_decision.denied,
            preset=grant_decision.preset,
            policy_version=grant_decision.policy_version,
            reason=grant_decision.reason,
            status=CapabilityGrantStatus(grant_decision.status),
        )
        context.session.add(grant)
        context.session.flush()
        context.event_store.append_event(
            run_id=context.run_id,
            source_type="capability_grant",
            source_id=grant.id,
            event_type=EventType.CAPABILITY_GRANT_CREATED,
            summary=f"Capability grant {grant.status.value} for {tool_name}.",
            payload={
                "tool_name": tool_name,
                "workflow_action_id": context.workflow_action_id,
                "requested": grant.requested_capabilities,
                "granted": grant.granted_capabilities,
                "denied": grant.denied_capabilities,
                "preset": grant.preset,
                "policy_version": grant.policy_version,
            },
        )

        tool_call = ToolCall(
            run_id=context.run_id,
            workflow_action_id=context.workflow_action_id,
            agent_session_id=context.agent_session_id,
            capability_grant_id=grant.id,
            sandbox_session_id=context.sandbox_session_id,
            parent_tool_call_id=context.parent_tool_call_id,
            tool_name=tool_name,
            input_summary=_summarize_payload(input_payload),
            input_payload=_redact(input_payload),
            output_summary="running",
            output_payload=None,
            status=ToolCallStatus.RUNNING,
            started_at=now_utc(),
        )
        context.session.add(tool_call)
        context.session.flush()
        context.event_store.append_event(
            run_id=context.run_id,
            source_type="tool_call",
            source_id=tool_call.id,
            event_type=EventType.TOOL_CALLED,
            summary=f"Tool {tool_name} called.",
            payload={
                "tool_call_id": tool_call.id,
                "workflow_action_id": context.workflow_action_id,
                "grant_id": grant.id,
                "status": tool_call.status.value,
                "input_summary": tool_call.input_summary,
            },
        )

        if grant.denied_capabilities:
            tool_call.status = ToolCallStatus.DENIED
            tool_call.ended_at = now_utc()
            tool_call.duration_ms = 0
            tool_call.output_summary = grant.reason
            tool_call.error_summary = grant.reason
            tool_call.output_payload = {"denied_capabilities": grant.denied_capabilities}
            context.session.flush()
            return {"status": "denied", "tool_call_id": tool_call.id, "capability_grant_id": grant.id, "reason": grant.reason}

        started = perf_counter()
        try:
            result_payload = spec.executor(
                replace(
                    context,
                    tool_call_id=tool_call.id,
                    capability_grant_id=grant.id,
                    granted_capabilities=list(grant.granted_capabilities),
                ),
                input_payload,
            )
        except Exception as exc:
            tool_call.status = ToolCallStatus.FAILED
            tool_call.error_summary = str(exc)[:1200]
            tool_call.output_summary = str(exc)[:1200]
            tool_call.output_payload = {"error": str(exc)}
            tool_call.ended_at = now_utc()
            tool_call.duration_ms = int((perf_counter() - started) * 1000)
            context.session.flush()
            raise

        tool_call.status = ToolCallStatus.SKIPPED if result_payload.get("status") == "skipped" else ToolCallStatus.COMPLETED
        tool_call.ended_at = now_utc()
        tool_call.duration_ms = int((perf_counter() - started) * 1000)
        tool_call.output_summary = str(result_payload.get("summary") or result_payload.get("status") or "completed")[:1200]
        tool_call.output_payload = _redact(result_payload)
        if result_payload.get("sandbox_session_id"):
            tool_call.sandbox_session_id = str(result_payload["sandbox_session_id"])
        context.session.flush()
        return {**result_payload, "tool_call_id": tool_call.id, "capability_grant_id": grant.id}


def _action_type_from_context(context: ToolContext) -> str | None:
    if context.workflow_action_id is None:
        return None
    action = context.session.get(WorkflowAction, context.workflow_action_id)
    return action.action_type.value if action is not None else None


def _summarize_payload(payload: dict[str, Any]) -> str:
    keys = ", ".join(sorted(payload.keys()))
    return f"keys={keys}"[:500] if keys else "empty input"


def _redact(value: Any) -> Any:
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, nested in value.items():
            lowered = str(key).lower()
            if any(marker in lowered for marker in ("secret", "token", "api_key", "password")):
                redacted[key] = "[redacted]"
            else:
                redacted[key] = _redact(nested)
        return redacted
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, str) and len(value) > 8_000:
        return value[:8_000] + "\n[truncated]"
    return value
