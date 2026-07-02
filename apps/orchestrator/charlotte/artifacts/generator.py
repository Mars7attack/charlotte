from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from charlotte.artifacts.contracts import (
    DecisionLogArtifact,
    DecisionLogEntry,
    DecisionTypeGroup,
    ProductScopeMvpArtifact,
    ProjectBriefArtifact,
    TechnicalArchitectureBriefArtifact,
    TestStrategyDraftArtifact,
)
from charlotte.artifacts.sources import ArtifactSourceBundle


def now_utc() -> datetime:
    return datetime.now(UTC)


class ArtifactGenerator:
    def generate(self, bundle: ArtifactSourceBundle) -> dict[str, Any]:
        artifact_type = bundle.spec.artifact_type
        if artifact_type == "project_brief":
            return self._project_brief(bundle).model_dump(mode="json")
        if artifact_type == "product_scope_mvp":
            return self._product_scope(bundle).model_dump(mode="json")
        if artifact_type == "technical_architecture_brief":
            return self._technical_architecture(bundle).model_dump(mode="json")
        if artifact_type == "test_strategy_draft":
            return self._test_strategy(bundle).model_dump(mode="json")
        if artifact_type == "decision_log":
            return self._decision_log(bundle).model_dump(mode="json")
        raise RuntimeError(f"Unsupported artifact type: {artifact_type}")

    def _project_brief(self, bundle: ArtifactSourceBundle) -> ProjectBriefArtifact:
        product = bundle.product_work_session.rollup_report or {}
        cto = bundle.cto_work_session.rollup_report or {}
        decisions = self._decision_titles(bundle)
        return ProjectBriefArtifact(
            title=bundle.spec.display_name,
            summary=self._fallback_text(
                product.get("synthesis"),
                cto.get("synthesis"),
                bundle.run.initial_prompt,
            ),
            problem_statement=self._fallback_text(
                bundle.run.initial_prompt,
                product.get("synthesis"),
                "The current sources define the project problem space but still require refinement.",
            ),
            target_users=self._non_empty_list(
                self._validated_finding_details(product),
                [f"Users described in the run prompt: {bundle.run.initial_prompt[:220]}"],
            )[:8],
            value_proposition=self._fallback_text(
                product.get("synthesis"),
                "The artifact consolidates the primary user value stated in current product sources.",
            ),
            product_hypothesis=self._fallback_text(
                (
                    f"{product.get('recommended_next_action')}: {product.get('synthesis')}"
                    if product.get("recommended_next_action") and product.get("synthesis")
                    else None
                ),
                product.get("synthesis"),
                "The current product hypothesis remains partially specified and should stay tied to the validated rollups.",
            ),
            mvp_summary=self._fallback_text(
                product.get("synthesis"),
                cto.get("synthesis"),
                "The MVP summary should remain aligned with the latest product and technical rollups.",
            ),
            key_technical_assumptions=self._non_empty_list(
                self._validated_finding_details(cto),
                [self._fallback_text(cto.get("synthesis"), "No explicit technical assumptions were validated yet in current sources.")],
            )[:10],
            key_decisions=self._non_empty_list(decisions, ["No persistent decision has been captured yet in current sources."])[:10],
            source_refs=bundle.source_refs,
            decisions_referenced=[decision.id for decision in bundle.decisions],
            open_questions=self._merged_questions(bundle),
            risks=self._merged_risks(bundle),
            generated_at=now_utc(),
        )

    def _product_scope(self, bundle: ArtifactSourceBundle) -> ProductScopeMvpArtifact:
        product = bundle.product_work_session.rollup_report or {}
        user_problems = self._validated_finding_details(product)
        must_have = self._rollup_recommendations(product)
        open_questions = self._merged_questions(bundle)
        return ProductScopeMvpArtifact(
            title=bundle.spec.display_name,
            summary=self._fallback_text(
                product.get("synthesis"),
                "This artifact captures the MVP product boundary derived from the current product rollup.",
            ),
            target_persona=self._fallback_text(
                user_problems[0] if user_problems else None,
                bundle.run.initial_prompt,
                "The target persona is not yet explicitly stabilized in current sources.",
            ),
            user_problems=self._non_empty_list(
                user_problems,
                ["No explicit user problem has been validated yet in current sources."],
            )[:12],
            must_have_features=self._non_empty_list(
                must_have,
                [self._fallback_text(product.get("synthesis"), "No explicit must-have feature was validated yet in current sources.")],
            )[:12],
            should_have_features=self._non_empty_list(
                open_questions,
                ["No explicit should-have feature has been validated yet in current sources."],
            )[:12],
            nice_to_have_features=self._non_empty_list(
                [self._fallback_text(question, None) for question in open_questions[1:]],
                ["No nice-to-have feature is explicitly supported by current sources yet."],
            )[:12],
            non_goals=self._non_empty_list(
                [f"Do not expand beyond the current MVP synthesis: {product.get('synthesis')}" if product.get("synthesis") else ""],
                ["Current sources do not state explicit non-goals yet; treat the validated MVP summary as the boundary."],
            )[:12],
            user_stories=self._non_empty_list(
                [f"As a target user, I need {item}" for item in must_have[:3]],
                ["As the primary user described by the run prompt, I need the MVP to stay aligned with the validated product rollup."],
            )[:12],
            acceptance_criteria=self._non_empty_list(
                [f"The MVP should satisfy: {item}" for item in must_have[:4]],
                ["Acceptance criteria remain partially open and should be refined from the current product rollup."],
            )[:12],
            product_risks=self._non_empty_list(self._merged_risks(bundle), ["No product risk has been made explicit yet in current sources."])[:12],
            decisions_and_open_questions=self._non_empty_list(
                [*self._decision_titles(bundle), *open_questions],
                ["No decision or open question has been captured yet in current sources."],
            )[:16],
            source_refs=bundle.source_refs,
            decisions_referenced=[decision.id for decision in bundle.decisions],
            open_questions=open_questions,
            risks=self._merged_risks(bundle),
            generated_at=now_utc(),
        )

    def _technical_architecture(self, bundle: ArtifactSourceBundle) -> TechnicalArchitectureBriefArtifact:
        cto = bundle.cto_work_session.rollup_report or {}
        snapshot_constraints = self._snapshot_constraints(bundle)
        technical_decisions = self._decision_titles(bundle, decision_type="technical")
        return TechnicalArchitectureBriefArtifact(
            title=bundle.spec.display_name,
            summary=self._fallback_text(
                cto.get("synthesis"),
                "This artifact captures the technical brief derived from the current CTO rollup.",
            ),
            architecture_summary=self._fallback_text(
                cto.get("synthesis"),
                "The architecture summary is not yet fully stabilized in current sources.",
            ),
            proposed_stack=self._non_empty_list(
                technical_decisions,
                [self._fallback_text(cto.get("synthesis"), "No explicit stack choice has been validated yet in current sources.")],
            )[:12],
            main_components=self._non_empty_list(
                self._validated_finding_details(cto),
                ["No explicit main component has been validated yet in current sources."],
            )[:12],
            data_model_assumptions=self._non_empty_list(
                snapshot_constraints,
                ["No explicit data-model assumption has been validated yet in current sources."],
            )[:12],
            integration_assumptions=self._non_empty_list(
                self._rollup_open_questions(cto),
                ["No integration assumption has been validated yet in current sources."],
            )[:12],
            operational_constraints=self._non_empty_list(
                snapshot_constraints,
                ["No explicit operational constraint has been validated yet in current sources."],
            )[:12],
            security_constraints=self._non_empty_list(
                [item for item in snapshot_constraints if "security" in item.lower() or "constraint" in item.lower()],
                ["No explicit security constraint has been validated yet in current sources."],
            )[:12],
            technical_risks=self._non_empty_list(self._merged_risks(bundle), ["No technical risk has been validated yet in current sources."])[:12],
            technical_decisions=self._non_empty_list(
                technical_decisions,
                ["No explicit technical decision has been validated yet in current sources."],
            )[:12],
            source_refs=bundle.source_refs,
            decisions_referenced=[decision.id for decision in bundle.decisions],
            open_questions=self._merged_questions(bundle),
            risks=self._merged_risks(bundle),
            generated_at=now_utc(),
        )

    def _test_strategy(self, bundle: ArtifactSourceBundle) -> TestStrategyDraftArtifact:
        cto = bundle.cto_work_session.rollup_report or {}
        return TestStrategyDraftArtifact(
            title=bundle.spec.display_name,
            summary=self._fallback_text(
                cto.get("synthesis"),
                "This artifact captures the draft test strategy aligned with the current CTO rollup.",
            ),
            test_goals=self._non_empty_list(
                self._validated_finding_details(cto),
                ["Keep the first test strategy aligned with the latest validated CTO findings."],
            )[:12],
            unit_test_scope=[
                "Artifact contracts must validate with Pydantic.",
                "Markdown rendering must stay deterministic for the five Phase 04 artifact types.",
                "Idempotency key generation must stay stable for identical source sets.",
            ],
            integration_test_scope=[
                "Artifact Manager persistence must create artifacts and versions with full causal metadata.",
                "Artifact workflow actions must be idempotent and emit causal events.",
                "Context packs for artifact generation and review must list their input sources.",
            ],
            e2e_test_scope=[
                "A mocked goal_control_plane run must produce the five Phase 04 artifacts.",
                "At least one artifact coherence review must execute through the review path.",
                "A repeated generation request with identical sources must skip version creation.",
            ],
            mocked_openrouter_strategy="Mock OpenRouter responses at the Model Router boundary and keep structured output validation active for artifact review flows.",
            manual_real_openrouter_validation=[
                "Start PostgreSQL and Redis.",
                "Apply Prisma migrations through the Phase 04 migration entrypoint.",
                "Run schema:check before launching orchestrator, worker, and dashboard.",
                "Create a goal_control_plane run and verify at least one artifact review traverses Model Router to OpenRouter.",
            ],
            dashboard_verification=[
                "The Artifacts page must list the five artifact keys.",
                "The current version, sources, markdown content, and errors must be visible.",
                "Timeline inspection must expose artifact_generation and artifact_review events.",
            ],
            data_and_migration_checks=[
                "Prisma remains the canonical schema.",
                "SQLAlchemy remains a strict mirror.",
                "Artifact and artifact_version rows must keep source_refs and causal IDs populated.",
            ],
            known_gaps=self._non_empty_list(
                self._rollup_open_questions(cto),
                ["The draft strategy still depends on future refinement of explicit acceptance criteria."],
            )[:12],
            source_refs=bundle.source_refs,
            decisions_referenced=[decision.id for decision in bundle.decisions],
            open_questions=self._merged_questions(bundle),
            risks=self._merged_risks(bundle),
            generated_at=now_utc(),
        )

    def _decision_log(self, bundle: ArtifactSourceBundle) -> DecisionLogArtifact:
        groups: dict[str, list[DecisionLogEntry]] = {}
        for decision in bundle.decisions:
            payload = decision.payload or {}
            entry = DecisionLogEntry(
                decision_id=decision.id,
                title=decision.title,
                status=decision.status.value,
                owner=str(payload.get("owner") or (decision.owner_agent.role if decision.owner_agent is not None else "unknown")),
                rationale=decision.rationale,
                alternatives_considered=decision.alternatives_considered,
                risks=list(payload.get("risks") or []),
                impacted_goals=list(payload.get("impacted_goals") or ([decision.goal_id] if decision.goal_id else [])),
                impacted_artifacts=list(payload.get("impacted_artifacts") or []),
                supersession_links=[decision.supersedes_decision_id] if decision.supersedes_decision_id else [],
                source_decision_ids=[decision.id],
            )
            groups.setdefault(decision.decision_type.value, []).append(entry)
        grouped = [
            DecisionTypeGroup(decision_type=decision_type, entries=entries)
            for decision_type, entries in sorted(groups.items())
        ]
        return DecisionLogArtifact(
            title=bundle.spec.display_name,
            summary=self._fallback_text(
                f"{len(bundle.decisions)} persistent decision(s) are currently tracked for this run.",
                "No persistent decision has been captured yet in current sources.",
            ),
            decisions_by_type=grouped,
            source_refs=bundle.source_refs,
            decisions_referenced=[decision.id for decision in bundle.decisions],
            open_questions=self._merged_questions(bundle),
            risks=self._merged_risks(bundle),
            generated_at=now_utc(),
        )

    def _decision_titles(self, bundle: ArtifactSourceBundle, *, decision_type: str | None = None) -> list[str]:
        values: list[str] = []
        for decision in bundle.decisions:
            if decision_type is not None and decision.decision_type.value != decision_type:
                continue
            values.append(f"{decision.title} ({decision.status.value})")
        return values

    def _validated_finding_details(self, report: dict[str, Any]) -> list[str]:
        findings = report.get("validated_findings")
        if not isinstance(findings, list):
            return []
        values: list[str] = []
        for item in findings:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            detail = str(item.get("detail") or "").strip()
            combined = f"{title}: {detail}" if title and detail else title or detail
            if combined:
                values.append(combined)
        return values

    def _rollup_recommendations(self, report: dict[str, Any]) -> list[str]:
        values = report.get("recommendations")
        if isinstance(values, list):
            return [str(item).strip() for item in values if str(item).strip()]
        recommended_next_action = str(report.get("recommended_next_action") or "").strip()
        return [recommended_next_action] if recommended_next_action else []

    def _rollup_open_questions(self, report: dict[str, Any]) -> list[str]:
        values = report.get("open_questions")
        if isinstance(values, list):
            return [str(item).strip() for item in values if str(item).strip()]
        return []

    def _merged_questions(self, bundle: ArtifactSourceBundle) -> list[str]:
        product = bundle.product_work_session.rollup_report or {}
        cto = bundle.cto_work_session.rollup_report or {}
        review_questions: list[str] = []
        for report in bundle.review_reports:
            payload = report.output_payload or {}
            review_questions.extend([str(item).strip() for item in payload.get("missing_elements", []) if str(item).strip()])
        return self._non_empty_list(
            [*self._rollup_open_questions(product), *self._rollup_open_questions(cto), *review_questions],
            ["Current sources still expose open questions that must remain visible in the artifact set."],
        )[:16]

    def _merged_risks(self, bundle: ArtifactSourceBundle) -> list[str]:
        product = bundle.product_work_session.rollup_report or {}
        cto = bundle.cto_work_session.rollup_report or {}
        risks: list[str] = []
        for report in (product, cto):
            values = report.get("risks")
            if isinstance(values, list):
                risks.extend([str(item).strip() for item in values if str(item).strip()])
        for report in bundle.review_reports:
            payload = report.output_payload or {}
            risks.extend([str(item).strip() for item in payload.get("risks", []) if str(item).strip()])
        return self._non_empty_list(
            risks,
            ["Current sources do not yet expose a fully stabilized risk list."],
        )[:16]

    def _snapshot_constraints(self, bundle: ArtifactSourceBundle) -> list[str]:
        values: list[str] = []
        for snapshot in bundle.role_snapshots:
            content = snapshot.content or {}
            constraints = content.get("constraints")
            if isinstance(constraints, list):
                values.extend([str(item).strip() for item in constraints if str(item).strip()])
        return values

    def _fallback_text(self, *values: str | None) -> str:
        for value in values:
            if value is None:
                continue
            text = str(value).strip()
            if text:
                return text
        return "Current sources do not yet provide a fully stabilized statement for this section."

    def _non_empty_list(self, values: list[str], fallback: list[str]) -> list[str]:
        normalized = [value.strip() for value in values if value and value.strip()]
        return normalized or fallback
