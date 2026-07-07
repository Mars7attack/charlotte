from __future__ import annotations

from typing import Any

from charlotte.github.client import GitHubClient
from charlotte.persistence.models import EventType
from charlotte.tools.registry import ToolRegistry, ToolSpec
from charlotte.tools.tool_context import ToolContext


def register_github_tools(registry: ToolRegistry) -> None:
    registry.register(
        ToolSpec(
            name="github.read_pr",
            input_schema={"type": "object"},
            output_contract="github_pr_context",
            required_capabilities=["read_repo", "network_access"],
            timeout_ms=20_000,
            executor=read_pr,
        )
    )
    registry.register(
        ToolSpec(
            name="github.comment_pr",
            input_schema={"type": "object"},
            output_contract="github_operation",
            required_capabilities=["network_access"],
            timeout_ms=20_000,
            executor=comment_pr,
        )
    )
    registry.register(
        ToolSpec(
            name="github.create_branch",
            input_schema={"type": "object"},
            output_contract="github_operation",
            required_capabilities=["network_access", "git_commit"],
            timeout_ms=20_000,
            executor=create_branch,
        )
    )
    registry.register(
        ToolSpec(
            name="github.commit_files",
            input_schema={"type": "object"},
            output_contract="github_operation",
            required_capabilities=["network_access", "git_commit"],
            timeout_ms=20_000,
            executor=commit_files,
        )
    )
    registry.register(
        ToolSpec(
            name="github.open_or_update_pr",
            input_schema={"type": "object"},
            output_contract="github_operation",
            required_capabilities=["network_access", "git_commit", "git_push"],
            timeout_ms=20_000,
            executor=open_or_update_pr,
        )
    )


def read_pr(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    owner = str(payload.get("owner") or "")
    repo = str(payload.get("repo") or "")
    number = int(payload.get("number") or 0)
    client = _client(context)
    pr = client.read_pull_request(owner, repo, number)
    files = client.read_pull_files(owner, repo, number)
    result = {"status": "completed", "summary": "github pr read", "pull_request": pr, "files": files}
    _event(context, "GitHub PR read completed.", result)
    return result


def comment_pr(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    owner = str(payload.get("owner") or "")
    repo = str(payload.get("repo") or "")
    number = int(payload.get("number") or 0)
    body = str(payload.get("body") or "")
    client = _client(context)
    result = client.comment_pr(owner, repo, number, body)
    result = {"status": result.get("status", "completed"), "summary": "github pr comment", "operation": result}
    _event(context, "GitHub PR comment completed.", result)
    return result


def create_branch(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    owner = str(payload.get("owner") or "")
    repo = str(payload.get("repo") or "")
    branch_name = str(payload.get("branch_name") or "")
    sha = str(payload.get("sha") or "")
    result = _client(context).create_branch(owner, repo, branch_name, sha)
    result = {"status": result.get("status", "completed"), "summary": "github branch create", "operation": result}
    _event(context, "GitHub branch create completed.", result)
    return result


def commit_files(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    owner = str(payload.get("owner") or "")
    repo = str(payload.get("repo") or "")
    branch_name = str(payload.get("branch_name") or "")
    message = str(payload.get("message") or "Charlotte sandbox commit")
    files = [item for item in payload.get("files", []) if isinstance(item, dict)]
    result = _client(context).commit_files(owner, repo, branch_name=branch_name, message=message, files=files)
    result = {"status": result.get("status", "completed"), "summary": "github files committed", "operation": result}
    _event(context, "GitHub files commit completed.", result)
    return result


def open_or_update_pr(context: ToolContext, payload: dict[str, Any]) -> dict[str, Any]:
    owner = str(payload.get("owner") or "")
    repo = str(payload.get("repo") or "")
    branch_name = str(payload.get("branch_name") or "")
    base = str(payload.get("base") or "main")
    title = str(payload.get("title") or "Charlotte proposal")
    body = str(payload.get("body") or "")
    result = _client(context).open_or_update_pr(owner, repo, branch_name=branch_name, base=base, title=title, body=body)
    result = {"status": result.get("status", "completed"), "summary": "github pr open/update", "operation": result}
    _event(context, "GitHub PR open/update completed.", result)
    return result


def _client(context: ToolContext) -> GitHubClient:
    network_scope = str(context.run_config.get("network_access") or "none")
    if network_scope != "github_api":
        raise RuntimeError("GitHub tools require network_access=github_api.")
    return GitHubClient(token=context.settings.github_token.strip() or None, base_url=context.settings.github_base_url)


def _event(context: ToolContext, summary: str, result: dict[str, Any]) -> None:
    context.event_store.append_event(
        run_id=context.run_id,
        source_type="github_operation",
        source_id=context.workflow_action_id,
        event_type=EventType.GITHUB_OPERATION_COMPLETED,
        summary=summary,
        payload={"workflow_action_id": context.workflow_action_id, "status": result.get("status")},
    )
