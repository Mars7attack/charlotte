from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from charlotte.tools.tool_context import ToolContext


ToolHandler = Callable[[ToolContext, dict[str, Any]], dict[str, Any]]


@dataclass(slots=True)
class ToolSpec:
    name: str
    input_schema: dict[str, Any]
    output_contract: str
    required_capabilities: list[str]
    timeout_ms: int
    executor: ToolHandler
    redaction_policy: dict[str, Any] = field(default_factory=dict)
    preset: str | None = None


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise RuntimeError(f"Tool {spec.name} already registered.")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise RuntimeError(f"Tool {name} is not registered.") from exc

    def all(self) -> list[ToolSpec]:
        return [self._tools[name] for name in sorted(self._tools)]


def build_default_registry() -> ToolRegistry:
    from charlotte.tools.github_tools import register_github_tools
    from charlotte.tools.prototype_tools import register_prototype_tools
    from charlotte.tools.repo_tools import register_repo_tools
    from charlotte.tools.sandbox_tools import register_sandbox_tools
    from charlotte.tools.web_tools import register_web_tools

    registry = ToolRegistry()
    register_sandbox_tools(registry)
    register_repo_tools(registry)
    register_prototype_tools(registry)
    register_github_tools(registry)
    register_web_tools(registry)
    return registry
