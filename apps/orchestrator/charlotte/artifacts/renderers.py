from __future__ import annotations

from collections.abc import Iterable
from typing import Any


def render_markdown(payload: dict[str, Any]) -> str:
    artifact_type = str(payload.get("artifact_type") or "").strip()
    title = str(payload.get("title") or artifact_type or "Artifact").strip()
    lines: list[str] = [f"# {title}", "", str(payload.get("summary") or "").strip(), ""]

    if artifact_type == "project_brief":
        lines.extend(_paragraph_section("Problem Statement", payload.get("problem_statement")))
        lines.extend(_list_section("Target Users", payload.get("target_users")))
        lines.extend(_paragraph_section("Value Proposition", payload.get("value_proposition")))
        lines.extend(_paragraph_section("Product Hypothesis", payload.get("product_hypothesis")))
        lines.extend(_paragraph_section("MVP Summary", payload.get("mvp_summary")))
        lines.extend(_list_section("Key Technical Assumptions", payload.get("key_technical_assumptions")))
        lines.extend(_list_section("Key Decisions", payload.get("key_decisions")))
    elif artifact_type == "product_scope_mvp":
        lines.extend(_paragraph_section("Target Persona", payload.get("target_persona")))
        lines.extend(_list_section("User Problems", payload.get("user_problems")))
        lines.extend(_list_section("Must-Have Features", payload.get("must_have_features")))
        lines.extend(_list_section("Should-Have Features", payload.get("should_have_features")))
        lines.extend(_list_section("Nice-to-Have Features", payload.get("nice_to_have_features")))
        lines.extend(_list_section("Non-Goals", payload.get("non_goals")))
        lines.extend(_list_section("User Stories", payload.get("user_stories")))
        lines.extend(_list_section("Acceptance Criteria", payload.get("acceptance_criteria")))
        lines.extend(_list_section("Product Risks", payload.get("product_risks")))
        lines.extend(_list_section("Decisions and Open Questions", payload.get("decisions_and_open_questions")))
    elif artifact_type == "technical_architecture_brief":
        lines.extend(_paragraph_section("Architecture Summary", payload.get("architecture_summary")))
        lines.extend(_list_section("Proposed Stack", payload.get("proposed_stack")))
        lines.extend(_list_section("Main Components", payload.get("main_components")))
        lines.extend(_list_section("Data Model Assumptions", payload.get("data_model_assumptions")))
        lines.extend(_list_section("Integration Assumptions", payload.get("integration_assumptions")))
        lines.extend(_list_section("Operational Constraints", payload.get("operational_constraints")))
        lines.extend(_list_section("Security Constraints", payload.get("security_constraints")))
        lines.extend(_list_section("Technical Risks", payload.get("technical_risks")))
        lines.extend(_list_section("Technical Decisions", payload.get("technical_decisions")))
    elif artifact_type == "test_strategy_draft":
        lines.extend(_list_section("Test Goals", payload.get("test_goals")))
        lines.extend(_list_section("Unit Test Scope", payload.get("unit_test_scope")))
        lines.extend(_list_section("Integration Test Scope", payload.get("integration_test_scope")))
        lines.extend(_list_section("E2E Test Scope", payload.get("e2e_test_scope")))
        lines.extend(_paragraph_section("Mocked OpenRouter Strategy", payload.get("mocked_openrouter_strategy")))
        lines.extend(_list_section("Manual Real OpenRouter Validation", payload.get("manual_real_openrouter_validation")))
        lines.extend(_list_section("Dashboard Verification", payload.get("dashboard_verification")))
        lines.extend(_list_section("Data and Migration Checks", payload.get("data_and_migration_checks")))
        lines.extend(_list_section("Known Gaps", payload.get("known_gaps")))
    elif artifact_type == "decision_log":
        lines.extend(["## Decisions By Type", ""])
        for group in payload.get("decisions_by_type", []):
            decision_type = str(group.get("decision_type") or "unknown").strip()
            lines.append(f"### {decision_type}")
            lines.append("")
            for entry in group.get("entries", []):
                lines.append(f"- **{entry.get('title', 'Decision')}**")
                lines.append(f"  Status: {entry.get('status', 'unknown')}")
                lines.append(f"  Owner: {entry.get('owner', 'unknown')}")
                lines.append(f"  Rationale: {entry.get('rationale', '')}")
                impacted_goals = entry.get("impacted_goals", [])
                if impacted_goals:
                    lines.append(f"  Impacted goals: {', '.join(str(item) for item in impacted_goals)}")
                impacted_artifacts = entry.get("impacted_artifacts", [])
                if impacted_artifacts:
                    lines.append(f"  Impacted artifacts: {', '.join(str(item) for item in impacted_artifacts)}")
                lines.append("")

    lines.extend(_list_section("Open Questions", payload.get("open_questions")))
    lines.extend(_list_section("Risks", payload.get("risks")))
    lines.extend(_sources_section(payload.get("source_refs")))
    return "\n".join(lines).strip() + "\n"


def _paragraph_section(title: str, value: Any) -> list[str]:
    text = str(value or "").strip()
    if not text:
        return []
    return [f"## {title}", "", text, ""]


def _list_section(title: str, values: Any) -> list[str]:
    items = [str(item).strip() for item in values or [] if str(item).strip()]
    if not items:
        return []
    return [f"## {title}", "", *[f"- {item}" for item in items], ""]


def _sources_section(values: Any) -> list[str]:
    refs = list(values or [])
    if not refs:
        return ["## Sources", "", "- No explicit source reference was captured.", ""]
    lines = ["## Sources", ""]
    for ref in refs:
        lines.append(
            "- "
            f"{ref.get('source_type', 'source')}:{ref.get('source_id', 'unknown')} "
            f"({ref.get('output_contract') or 'n/a'}, hash={ref.get('content_hash', 'n/a')[:12]})"
        )
    lines.append("")
    return lines
