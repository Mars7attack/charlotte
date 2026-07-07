from __future__ import annotations

from typing import Any

from charlotte.tools.registry import ToolRegistry, ToolSpec
from charlotte.tools.tool_context import ToolContext


def register_web_tools(registry: ToolRegistry) -> None:
    registry.register(
        ToolSpec(
            name="web.search",
            input_schema={"type": "object"},
            output_contract="web_search_report",
            required_capabilities=["web_search"],
            timeout_ms=10_000,
            preset="research",
            executor=web_search,
        )
    )


def web_search(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "skipped",
        "summary": "web search is observable but no network research backend is enabled in Phase 08 local sandbox",
        "query": str(payload.get("query") or ""),
        "results": [],
    }
