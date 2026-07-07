from __future__ import annotations

from dataclasses import dataclass
from typing import Any


POLICY_VERSION = "phase08.v1"

KNOWN_CAPABILITIES: set[str] = {
    "read_artifacts",
    "write_artifacts",
    "read_repo",
    "write_workspace",
    "run_shell",
    "run_tests",
    "install_packages",
    "web_search",
    "network_access",
    "git_commit",
    "git_push",
    "get_state_digest",
    "get_recent_events",
    "get_metrics_snapshot",
}

SENSITIVE_DENYLIST: set[str] = {
    "access_secrets",
    "deploy",
    "merge_pr",
    "force_push",
    "delete_branch",
    "network_free",
    "host_filesystem_write",
}

PRESETS: dict[str, set[str]] = {
    "context_only": {"get_state_digest", "get_recent_events", "get_metrics_snapshot"},
    "research": {"web_search", "get_state_digest", "get_recent_events"},
    "repo_review": {"read_repo", "get_state_digest", "get_recent_events"},
    "prototype": {"read_repo", "write_workspace", "read_artifacts", "write_artifacts", "run_tests"},
    "dev_exec": {"read_repo", "write_workspace", "read_artifacts", "write_artifacts", "run_tests", "run_shell"},
    "dangerous_manual_only": set(),
}

ACTION_PRESETS: dict[str, str] = {
    "repo_exploration": "repo_review",
    "prototype_task": "prototype",
    "research_task": "research",
}


@dataclass(slots=True)
class CapabilityGrantDecision:
    requested: list[str]
    granted: list[str]
    denied: list[str]
    preset: str | None
    reason: str
    status: str
    policy_version: str = POLICY_VERSION


class CapabilityPolicy:
    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config or {}

    def resolve(
        self,
        *,
        action_type: str | None,
        agent_role: str | None,
        requested_capabilities: list[str],
        preset: str | None,
        reason: str,
        run_config: dict[str, Any] | None = None,
    ) -> CapabilityGrantDecision:
        requested = _unique([str(item).strip() for item in requested_capabilities if str(item).strip()])
        effective_preset = preset or (ACTION_PRESETS.get(action_type or "") if action_type else None)
        if effective_preset and effective_preset in PRESETS:
            requested = _unique([*PRESETS[effective_preset], *requested])

        denied: list[str] = []
        granted: list[str] = []
        run_config = run_config or {}
        network_scope = str(run_config.get("network_access") or "none")

        if not reason.strip():
            denied.extend(requested)
            return CapabilityGrantDecision(
                requested=requested,
                granted=[],
                denied=_unique(denied),
                preset=effective_preset,
                reason="Capability grant denied: reason is required.",
                status="denied",
            )

        if effective_preset == "dangerous_manual_only":
            denied.extend(requested)
            return CapabilityGrantDecision(
                requested=requested,
                granted=[],
                denied=_unique(denied),
                preset=effective_preset,
                reason="dangerous_manual_only is declared but refused automatically in Phase 08.",
                status="denied",
            )

        for capability in requested:
            if capability in SENSITIVE_DENYLIST:
                denied.append(capability)
                continue
            if capability == "network_access" and network_scope == "free":
                denied.append(capability)
                continue
            if capability not in KNOWN_CAPABILITIES:
                denied.append(capability)
                continue
            granted.append(capability)

        if "install_packages" in granted and network_scope not in {"package_registry"}:
            granted.remove("install_packages")
            denied.append("install_packages")
        if "git_push" in granted and "git_commit" not in granted:
            denied.append("git_push")
            granted = [item for item in granted if item != "git_push"]

        return CapabilityGrantDecision(
            requested=requested,
            granted=_unique(granted),
            denied=_unique(denied),
            preset=effective_preset,
            reason=f"{reason.strip()} (agent={agent_role or 'unknown'}, action={action_type or 'unknown'})",
            status="denied" if denied else "granted",
        )


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result
