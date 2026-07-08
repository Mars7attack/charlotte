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
                unresolved_questions = entry.get("unresolved_questions", [])
                if unresolved_questions:
                    lines.append(f"  Unresolved questions: {', '.join(str(item) for item in unresolved_questions)}")
                if entry.get("source_work_session_id"):
                    lines.append(f"  Source work session: {entry.get('source_work_session_id')}")
                if entry.get("source_discussion_id"):
                    lines.append(f"  Source discussion: {entry.get('source_discussion_id')}")
                lines.append("")
    elif artifact_type == "prd":
        lines.extend(_paragraph_section("Problem Statement", payload.get("problem_statement")))
        lines.extend(_list_section("Target Users", payload.get("target_users")))
        lines.extend(_list_section("Personas", payload.get("personas")))
        lines.extend(_list_section("User Problems", payload.get("user_problems")))
        lines.extend(_paragraph_section("Value Proposition", payload.get("value_proposition")))
        lines.extend(_list_section("Product Goals", payload.get("product_goals")))
        lines.extend(_list_section("Non-Goals", payload.get("non_goals")))
        lines.extend(_list_section("MVP Scope", payload.get("mvp_scope")))
        lines.extend(_list_section("User Stories", payload.get("user_stories")))
        lines.extend(_list_section("Acceptance Criteria", payload.get("acceptance_criteria")))
        lines.extend(_list_section("Success Metrics", payload.get("success_metrics")))
        lines.extend(_list_section("Constraints", payload.get("constraints")))
        lines.extend(_list_section("Dependencies", payload.get("dependencies")))
    elif artifact_type == "tech_spec":
        lines.extend(_paragraph_section("Architecture Summary", payload.get("architecture_summary")))
        lines.extend(_list_section("Proposed Stack", payload.get("proposed_stack")))
        lines.extend(_list_section("Components", payload.get("components")))
        lines.extend(_list_section("Data Model Assumptions", payload.get("data_model_assumptions")))
        lines.extend(_list_section("API Assumptions", payload.get("api_assumptions")))
        lines.extend(_list_section("Orchestration Assumptions", payload.get("orchestration_assumptions")))
        lines.extend(_list_section("Integrations", payload.get("integrations")))
        lines.extend(_list_section("Security and Privacy Constraints", payload.get("security_and_privacy_constraints")))
        lines.extend(_list_section("Operational Constraints", payload.get("operational_constraints")))
        lines.extend(_list_section("Testing Strategy", payload.get("testing_strategy")))
        lines.extend(_list_section("Known Technical Gaps", payload.get("known_technical_gaps")))
    elif artifact_type == "marketing_plan":
        lines.extend(_list_section("Target Segment", payload.get("target_segment")))
        lines.extend(_paragraph_section("Positioning", payload.get("positioning")))
        lines.extend(_paragraph_section("Promise", payload.get("promise")))
        lines.extend(_list_section("Messaging Pillars", payload.get("messaging_pillars")))
        lines.extend(_list_section("Competitive Assumptions", payload.get("light_competitive_assumptions")))
        lines.extend(_list_section("Acquisition Channels", payload.get("acquisition_channels")))
        lines.extend(_list_section("Launch Messages", payload.get("launch_messages")))
        lines.extend(_list_section("Landing Page Copy Text", payload.get("landing_page_copy_text")))
        lines.extend(_list_section("Content Ideas", payload.get("content_ideas")))
        lines.extend(_list_section("Marketing Risks", payload.get("marketing_risks")))
    elif artifact_type == "backlog":
        lines.extend(_list_section("Epics", payload.get("epics")))
        lines.extend(_list_section("User Stories", payload.get("user_stories")))
        lines.extend(_list_section("Priority", payload.get("priority")))
        lines.extend(_list_section("Acceptance Criteria", payload.get("acceptance_criteria")))
        lines.extend(_list_section("Dependencies", payload.get("dependencies")))
        lines.extend(_list_section("Suggested Milestones", payload.get("suggested_milestones")))
        lines.extend(_list_section("Out of Scope", payload.get("out_of_scope")))
        lines.extend(_list_section("Linked PRD Sections", payload.get("linked_prd_sections")))
        lines.extend(_list_section("Linked Tech Constraints", payload.get("linked_tech_constraints")))
    elif artifact_type == "risk_review":
        lines.extend(_list_section("Product Risks", payload.get("product_risks")))
        lines.extend(_list_section("Technical Risks", payload.get("technical_risks")))
        lines.extend(_list_section("Marketing Risks", payload.get("marketing_risks")))
        lines.extend(_list_section("Execution Risks", payload.get("execution_risks")))
        lines.extend(_list_section("Cost and Timing Risks", payload.get("cost_and_timing_risks")))
        lines.extend(_list_section("Quality Risks", payload.get("quality_risks")))
        lines.extend(_list_section("Unresolved Contradictions", payload.get("unresolved_contradictions")))
        lines.extend(_list_section("Severity", payload.get("severity")))
        lines.extend(_list_section("Mitigation Options", payload.get("mitigation_options")))
        lines.extend(_list_section("Owner or Recommended Owner", payload.get("owner_or_recommended_owner")))
        lines.extend(_list_section("Escalation Needs", payload.get("escalation_needs")))
    elif artifact_type == "final_report_readiness":
        lines.extend(_list_section("Artifacts Present", payload.get("artifacts_present")))
        lines.extend(_list_section("Artifacts Missing", payload.get("artifacts_missing")))
        lines.extend(_readiness_section(payload.get("readiness_per_artifact")))
        lines.extend(_list_section("Required Goals Status", payload.get("required_goals_status")))
        lines.extend(_list_section("Unresolved Blockers", payload.get("unresolved_blockers")))
        lines.extend(_list_section("Unresolved Arbitration Needs", payload.get("unresolved_arbitration_needs")))
        lines.extend(_list_section("Unresolved Source Gaps", payload.get("unresolved_source_gaps")))
        lines.extend(_list_section("Quality Signals", payload.get("quality_signals")))
        lines.extend(_list_section("Final Report Sections Draftable", payload.get("final_report_sections_draftable")))
        lines.extend(_list_section("Final Report Sections Blocked", payload.get("final_report_sections_blocked")))
        lines.extend(_list_section("Recommended Next Actions", payload.get("recommended_next_actions")))
        lines.extend(_paragraph_section("Final Validation Statement", payload.get("final_validation_statement")))
    elif artifact_type == "final_report":
        lines.extend(_paragraph_section("Concept", payload.get("concept")))
        lines.extend(_list_section("MVP et scope", payload.get("mvp_and_scope")))
        lines.extend(_list_section("Architecture", payload.get("architecture")))
        lines.extend(_list_section("Marketing", payload.get("marketing")))
        lines.extend(_list_section("Backlog", payload.get("backlog")))
        lines.extend(_list_section("Risques", payload.get("risks")))
        lines.extend(_list_section("Decisions", payload.get("decisions")))
        lines.extend(_list_section("Open questions", payload.get("open_questions")))
        lines.extend(_list_section("Metrics", payload.get("metrics")))
        lines.extend(_list_section("Timeline", payload.get("timeline")))
        lines.extend(_list_section("Prototypes et GitHub", payload.get("prototypes_and_github")))
        lines.extend(_list_section("Second Brain candidates", payload.get("second_brain_candidates")))
        lines.extend(_list_section("Limitations", payload.get("limitations")))
        final_review = payload.get("final_review")
        if isinstance(final_review, dict):
            lines.extend(
                _list_section(
                    "Final review",
                    [
                        f"{key}: {value}"
                        for key, value in final_review.items()
                        if str(value).strip()
                    ],
                )
            )
        director_validation = payload.get("project_director_validation")
        if isinstance(director_validation, dict):
            lines.extend(
                _list_section(
                    "Project Director validation",
                    [
                        f"{key}: {value}"
                        for key, value in director_validation.items()
                        if str(value).strip()
                    ],
                )
            )

    lines.extend(_list_section("Assumptions", payload.get("assumptions")))
    lines.extend(_list_section("Open Questions", payload.get("open_questions")))
    lines.extend(_list_section("Known Gaps", payload.get("known_gaps")))
    lines.extend(_list_section("Readiness Blockers", payload.get("readiness_blockers")))
    lines.extend(_list_section("Decisions Referenced", payload.get("decisions_referenced")))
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


def _readiness_section(values: Any) -> list[str]:
    items = list(values or [])
    if not items:
        return []
    lines = ["## Readiness Per Artifact", ""]
    for item in items:
        lines.append(
            f"- {item.get('artifact_key', 'artifact')} -> {item.get('readiness_status', 'unknown')}"
        )
        blockers = item.get("readiness_blockers") or []
        if blockers:
            lines.append(f"  Blockers: {', '.join(str(value) for value in blockers)}")
        gaps = item.get("known_gaps") or []
        if gaps:
            lines.append(f"  Gaps: {', '.join(str(value) for value in gaps)}")
    lines.append("")
    return lines
