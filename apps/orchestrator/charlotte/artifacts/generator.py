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
from charlotte.artifacts.readiness import build_artifact_readiness, derive_readiness_status
from charlotte.artifacts.sources import ArtifactSourceBundle
from charlotte.artifacts.v1_contracts import (
    BacklogArtifact,
    FinalReportReadinessArtifact,
    MarketingPlanArtifact,
    PrdArtifact,
    RiskReviewArtifact,
    TechSpecArtifact,
)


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
        if artifact_type == "prd":
            return self._prd(bundle).model_dump(mode="json")
        if artifact_type == "tech_spec":
            return self._tech_spec(bundle).model_dump(mode="json")
        if artifact_type == "marketing_plan":
            return self._marketing_plan(bundle).model_dump(mode="json")
        if artifact_type == "backlog":
            return self._backlog(bundle).model_dump(mode="json")
        if artifact_type == "risk_review":
            return self._risk_review(bundle).model_dump(mode="json")
        if artifact_type == "final_report_readiness":
            return self._final_report_readiness(bundle).model_dump(mode="json")
        raise RuntimeError(f"Unsupported artifact type: {artifact_type}")

    def _project_brief(self, bundle: ArtifactSourceBundle) -> ProjectBriefArtifact:
        product = bundle.product_work_session.rollup_report if bundle.product_work_session else {}
        cto = bundle.cto_work_session.rollup_report if bundle.cto_work_session else {}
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
        product = bundle.product_work_session.rollup_report if bundle.product_work_session else {}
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
        cto = bundle.cto_work_session.rollup_report if bundle.cto_work_session else {}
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
        cto = bundle.cto_work_session.rollup_report if bundle.cto_work_session else {}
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
        unresolved_questions = self._merged_questions(bundle)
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
                source_work_session_id=decision.source_work_session_id,
                source_agent_session_id=decision.source_agent_session_id,
                source_discussion_id=decision.source_discussion_id,
                source_arbitration_agent_session_id=decision.source_arbitration_agent_session_id,
                unresolved_questions=unresolved_questions[:4],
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
            open_questions=unresolved_questions,
            risks=self._merged_risks(bundle),
            generated_at=now_utc(),
        )

    def _prd(self, bundle: ArtifactSourceBundle) -> PrdArtifact:
        product = bundle.product_work_session.rollup_report if bundle.product_work_session else {}
        cto = bundle.cto_work_session.rollup_report if bundle.cto_work_session else {}
        assumptions = self._assumptions(bundle, extra=[
            "Current PRD remains bounded to validated product, technical, and decision sources.",
        ])
        known_gaps = list(bundle.source_gaps)
        blockers = self._blockers_from_gaps(known_gaps)
        readiness_status = derive_readiness_status(
            blockers=blockers,
            known_gaps=known_gaps,
            has_minimum_content=bool(product or cto),
        )
        return PrdArtifact(
            **self._v1_base(
                bundle,
                summary=self._fallback_text(product.get("synthesis"), bundle.run.initial_prompt),
                assumptions=assumptions,
                known_gaps=known_gaps,
                readiness_blockers=blockers,
                readiness_status=readiness_status,
            ),
            problem_statement=self._fallback_text(bundle.run.initial_prompt, product.get("synthesis")),
            target_users=self._non_empty_list(self._validated_finding_details(product), ["Target users remain implicit in the current sources."])[:12],
            personas=self._non_empty_list(self._artifact_list(bundle, "02_product_scope_mvp", "user_stories"), ["Primary student persona remains to be sharpened in follow-up work."])[:12],
            user_problems=self._non_empty_list(self._validated_finding_details(product), ["Current sources do not yet isolate user problems cleanly."])[:16],
            value_proposition=self._fallback_text(product.get("synthesis"), "Current sources suggest a focused learning workflow value proposition."),
            product_goals=self._non_empty_list(self._rollup_recommendations(product), ["Clarify the product goal stack from the latest product rollup."])[:12],
            non_goals=self._non_empty_list(self._artifact_list(bundle, "02_product_scope_mvp", "non_goals"), ["Do not expand beyond the validated MVP boundary."])[:12],
            mvp_scope=self._non_empty_list(self._artifact_list(bundle, "02_product_scope_mvp", "must_have_features"), ["MVP scope still depends on follow-up product refinement."])[:16],
            user_stories=self._non_empty_list(self._artifact_list(bundle, "02_product_scope_mvp", "user_stories"), ["User stories still need more explicit source coverage."])[:16],
            acceptance_criteria=self._non_empty_list(self._artifact_list(bundle, "02_product_scope_mvp", "acceptance_criteria"), ["Acceptance criteria remain partially open in current sources."])[:16],
            success_metrics=self._non_empty_list(self._artifact_list(bundle, "01_project_brief", "key_decisions"), ["Success metrics remain to be clarified from validated product goals."])[:12],
            constraints=self._non_empty_list(self._snapshot_constraints(bundle), ["Keep Prisma canonical, SQLAlchemy mirrored, and the run observable."])[:16],
            dependencies=self._non_empty_list(self._decision_titles(bundle), ["PRD dependencies remain partially implicit in current sources."])[:16],
            risks=self._merged_risks(bundle),
        )

    def _tech_spec(self, bundle: ArtifactSourceBundle) -> TechSpecArtifact:
        cto = bundle.cto_work_session.rollup_report if bundle.cto_work_session else {}
        assumptions = self._assumptions(bundle, extra=[
            "Technical specification stays aligned with validated CTO rollups and current architecture artifacts.",
        ])
        known_gaps = list(bundle.source_gaps)
        blockers = self._blockers_from_gaps(known_gaps)
        readiness_status = derive_readiness_status(
            blockers=blockers,
            known_gaps=known_gaps,
            has_minimum_content=bool(cto),
        )
        return TechSpecArtifact(
            **self._v1_base(
                bundle,
                summary=self._fallback_text(cto.get("synthesis"), "Current sources support an initial technical specification draft."),
                assumptions=assumptions,
                known_gaps=known_gaps,
                readiness_blockers=blockers,
                readiness_status=readiness_status,
            ),
            architecture_summary=self._fallback_text(cto.get("synthesis"), "The technical specification still depends on CTO synthesis."),
            proposed_stack=self._non_empty_list(self._decision_titles(bundle, decision_type="technical"), ["Stack choices remain partially open in current sources."])[:16],
            components=self._non_empty_list(self._validated_finding_details(cto), ["Core components remain partially open in the current technical rollup."])[:16],
            data_model_assumptions=self._non_empty_list(self._snapshot_constraints(bundle), ["Data model assumptions remain implicit in current sources."])[:16],
            api_assumptions=self._non_empty_list(self._artifact_list(bundle, "03_technical_architecture_brief", "integration_assumptions"), ["API assumptions remain to be refined from the technical brief."])[:16],
            orchestration_assumptions=self._non_empty_list(self._artifact_list(bundle, "03_technical_architecture_brief", "operational_constraints"), ["Orchestration assumptions remain to be clarified."])[:16],
            integrations=self._non_empty_list(self._artifact_list(bundle, "03_technical_architecture_brief", "integration_assumptions"), ["Integration assumptions remain partially open."])[:16],
            security_and_privacy_constraints=self._non_empty_list(self._artifact_list(bundle, "03_technical_architecture_brief", "security_constraints"), ["Security and privacy constraints need further validation."])[:16],
            operational_constraints=self._non_empty_list(self._artifact_list(bundle, "03_technical_architecture_brief", "operational_constraints"), ["Operational constraints remain partially open."])[:16],
            testing_strategy=self._non_empty_list(self._artifact_list(bundle, "04_test_strategy_draft", "integration_test_scope"), ["Testing strategy still depends on the latest test strategy draft."])[:16],
            known_technical_gaps=self._non_empty_list(known_gaps, ["No critical technical gap is currently persisted."])[:16],
            risks=self._merged_risks(bundle),
        )

    def _marketing_plan(self, bundle: ArtifactSourceBundle) -> MarketingPlanArtifact:
        marketing = bundle.marketing_work_session.rollup_report if bundle.marketing_work_session else {}
        product = bundle.product_work_session.rollup_report if bundle.product_work_session else {}
        assumptions = self._assumptions(bundle, extra=[
            "Without controlled external research, market claims remain bounded assumptions.",
        ])
        known_gaps = list(bundle.source_gaps)
        if bundle.marketing_work_session is None:
            known_gaps.append("Marketing rollup is missing; market-specific claims remain assumptions.")
        blockers = self._blockers_from_gaps([gap for gap in known_gaps if "marketing" in gap.lower()])
        readiness_status = derive_readiness_status(
            blockers=blockers,
            known_gaps=known_gaps,
            has_minimum_content=bool(marketing or product),
        )
        return MarketingPlanArtifact(
            **self._v1_base(
                bundle,
                summary=self._fallback_text(marketing.get("synthesis"), product.get("synthesis"), "Current sources support a bounded marketing plan draft."),
                assumptions=assumptions,
                known_gaps=known_gaps,
                readiness_blockers=blockers,
                readiness_status=readiness_status,
            ),
            target_segment=self._non_empty_list(self._validated_finding_details(marketing), ["Target segment remains inferred from product sources."])[:12],
            positioning=self._fallback_text(marketing.get("synthesis"), product.get("synthesis"), "Positioning remains provisional in the absence of dedicated marketing output."),
            promise=self._fallback_text(
                marketing.get("synthesis"),
                product.get("synthesis"),
                "Marketing promise remains provisional until a dedicated marketing rollup is available.",
            ),
            messaging_pillars=self._non_empty_list(self._rollup_recommendations(marketing), ["Messaging pillars remain to be refined from a dedicated marketing rollup."])[:12],
            light_competitive_assumptions=self._non_empty_list(self._rollup_open_questions(marketing), ["Competitive assumptions remain bounded to explicit assumptions."])[:12],
            acquisition_channels=self._non_empty_list(self._artifact_list(bundle, "02_prd", "success_metrics"), ["Acquisition channels remain hypotheses pending richer marketing input."])[:12],
            launch_messages=self._non_empty_list(self._artifact_list(bundle, "02_prd", "value_proposition"), ["Launch messages remain provisional."])[:12],
            landing_page_copy_text=self._non_empty_list(self._artifact_list(bundle, "02_prd", "user_stories"), ["Landing copy remains provisional and text-only."])[:16],
            content_ideas=self._non_empty_list(self._artifact_list(bundle, "05_backlog", "epics"), ["Content ideas remain provisional and source-bound."])[:16],
            marketing_risks=self._non_empty_list(self._merged_risks(bundle), ["Marketing risks remain provisional in the absence of richer market sources."])[:16],
        )

    def _backlog(self, bundle: ArtifactSourceBundle) -> BacklogArtifact:
        assumptions = self._assumptions(bundle, extra=[
            "Backlog priority remains tied to the current PRD, MVP scope, and technical constraints.",
        ])
        known_gaps = list(bundle.source_gaps)
        blockers = self._blockers_from_gaps(known_gaps)
        readiness_status = derive_readiness_status(
            blockers=blockers,
            known_gaps=known_gaps,
            has_minimum_content=True,
        )
        return BacklogArtifact(
            **self._v1_base(
                bundle,
                summary="The backlog consolidates product scope, current PRD coverage, technical constraints, and persistent decisions.",
                assumptions=assumptions,
                known_gaps=known_gaps,
                readiness_blockers=blockers,
                readiness_status=readiness_status,
            ),
            epics=self._non_empty_list(self._artifact_list(bundle, "02_product_scope_mvp", "must_have_features"), ["Epic structure remains provisional."])[:16],
            user_stories=self._non_empty_list(self._artifact_list(bundle, "02_prd", "user_stories"), ["Backlog user stories remain provisional."])[:24],
            priority=self._non_empty_list(self._rollup_recommendations(bundle.product_work_session.rollup_report if bundle.product_work_session else {}), ["Priority order remains provisional."])[:16],
            acceptance_criteria=self._non_empty_list(self._artifact_list(bundle, "02_prd", "acceptance_criteria"), ["Acceptance criteria remain partially open."])[:24],
            dependencies=self._non_empty_list(self._decision_titles(bundle), ["Dependencies remain partially implicit."])[:16],
            risks=self._merged_risks(bundle),
            suggested_milestones=self._non_empty_list(self._artifact_list(bundle, "04_test_strategy_draft", "e2e_test_scope"), ["Milestones remain provisional."])[:16],
            out_of_scope=self._non_empty_list(self._artifact_list(bundle, "02_product_scope_mvp", "non_goals"), ["Out-of-scope guardrails remain tied to the MVP boundary."])[:16],
            linked_prd_sections=self._non_empty_list(self._artifact_list(bundle, "02_prd", "product_goals"), ["PRD linkage remains provisional."])[:16],
            linked_tech_constraints=self._non_empty_list(self._artifact_list(bundle, "03_tech_spec", "operational_constraints"), ["Technical constraints remain provisional."])[:16],
        )

    def _risk_review(self, bundle: ArtifactSourceBundle) -> RiskReviewArtifact:
        assumptions = self._assumptions(bundle, extra=[
            "Risk review aggregates current signals and does not finalize the run.",
        ])
        known_gaps = list(bundle.source_gaps)
        blockers = self._blockers_from_gaps([])
        readiness_status = derive_readiness_status(
            blockers=blockers,
            known_gaps=known_gaps,
            has_minimum_content=bool(bundle.decisions or bundle.review_reports),
        )
        contradictions = self._review_contradictions(bundle)
        return RiskReviewArtifact(
            **self._v1_base(
                bundle,
                summary="The risk review consolidates product, technical, marketing, execution, and quality signals from the latest run state.",
                assumptions=assumptions,
                known_gaps=known_gaps,
                readiness_blockers=blockers,
                readiness_status=readiness_status,
            ),
            product_risks=self._non_empty_list(self._artifact_list(bundle, "02_prd", "risks"), ["Product risks remain provisional."])[:16],
            technical_risks=self._non_empty_list(self._artifact_list(bundle, "03_tech_spec", "risks"), ["Technical risks remain provisional."])[:16],
            marketing_risks=self._non_empty_list(self._artifact_list(bundle, "04_marketing_plan", "marketing_risks"), ["Marketing risks remain provisional."])[:16],
            execution_risks=self._non_empty_list(self._merged_risks(bundle), ["Execution risks remain provisional."])[:16],
            cost_and_timing_risks=self._non_empty_list(self._rollup_open_questions(bundle.cto_work_session.rollup_report if bundle.cto_work_session else {}), ["Cost and timing risks remain provisional."])[:16],
            quality_risks=self._non_empty_list([str(report.output_payload.get("overall_signal")) for report in bundle.review_reports if report.output_payload], ["Quality risks remain provisional."])[:16],
            unresolved_contradictions=self._non_empty_list(contradictions, ["No explicit contradiction has been persisted yet."])[:16],
            severity=self._non_empty_list([signal.get("severity", "") for signal in self._quality_signals(bundle)], ["medium"])[:16],
            mitigation_options=self._non_empty_list(self._decision_titles(bundle), ["Mitigation options remain provisional."])[:16],
            owner_or_recommended_owner=self._non_empty_list([decision.owner_agent.role for decision in bundle.decisions if decision.owner_agent is not None], ["project_director"])[:16],
            escalation_needs=self._non_empty_list(self._merged_questions(bundle), ["Escalation needs remain provisional."])[:16],
        )

    def _final_report_readiness(self, bundle: ArtifactSourceBundle) -> FinalReportReadinessArtifact:
        assumptions = self._assumptions(bundle, extra=[
            "This output is a bounded readiness signal and not a final run validation.",
        ])
        current_v1_artifacts = [
            artifact for artifact in bundle.current_artifacts if artifact.current_version is not None and artifact.artifact_key != "final_report_readiness"
        ]
        readiness_items = []
        artifacts_present: list[str] = []
        artifacts_missing: list[str] = []
        for candidate_spec_key in ("02_prd", "03_tech_spec", "04_marketing_plan", "05_backlog", "06_risk_review"):
            artifact = bundle.artifacts_by_key.get(candidate_spec_key)
            if artifact is None or artifact.current_version is None:
                artifacts_missing.append(candidate_spec_key)
                readiness_items.append(
                    build_artifact_readiness(
                        artifact_key=candidate_spec_key,
                        canonical_key=candidate_spec_key.split("_", 1)[-1],
                        artifact_family="v1",
                        readiness_status="blocked",
                        readiness_blockers=["Artifact is missing from the current run state."],
                        known_gaps=["Artifact has not been generated yet."],
                        source_coverage=[],
                    )
                )
                continue
            artifacts_present.append(candidate_spec_key)
            payload = artifact.current_version.structured_payload or {}
            readiness_items.append(
                build_artifact_readiness(
                    artifact_key=artifact.artifact_key,
                    canonical_key=str(artifact.canonical_key or artifact.artifact_key),
                    artifact_family=str(artifact.artifact_family or "v1"),
                    readiness_status=str(payload.get("readiness_status") or artifact.status.value),
                    readiness_blockers=list(payload.get("readiness_blockers") or []),
                    known_gaps=list(payload.get("known_gaps") or []),
                    source_coverage=bundle.source_coverage,
                    current_version_id=artifact.current_version.id,
                )
            )
        known_gaps = list(bundle.source_gaps)
        blockers = [
            *(["At least one V1 artifact is still missing."] if artifacts_missing else []),
            *[item for item in known_gaps if item],
        ]
        readiness_status = derive_readiness_status(
            blockers=blockers,
            known_gaps=known_gaps,
            has_minimum_content=bool(current_v1_artifacts),
        )
        return FinalReportReadinessArtifact(
            **self._v1_base(
                bundle,
                summary="Final report readiness captures which V1 artifacts are present, what remains blocked, and why final validation is still out of scope.",
                assumptions=assumptions,
                known_gaps=known_gaps,
                readiness_blockers=blockers,
                readiness_status=readiness_status,
            ),
            artifacts_present=artifacts_present,
            artifacts_missing=artifacts_missing,
            readiness_per_artifact=readiness_items,
            required_goals_status=[f"{goal.title}:{goal.status.value}" for goal in bundle.run.goals if goal.priority.value == "required"],
            unresolved_blockers=blockers,
            unresolved_arbitration_needs=self._non_empty_list(self._review_decision_questions(bundle), []),
            unresolved_source_gaps=known_gaps,
            quality_signals=self._non_empty_list([str(report.output_payload.get("overall_signal") or "") for report in bundle.review_reports if report.output_payload], []),
            final_report_sections_draftable=self._non_empty_list(artifacts_present, ["No final-report section is currently draftable."])[:16],
            final_report_sections_blocked=self._non_empty_list(artifacts_missing, ["No blocking section is currently identified."])[:16],
            recommended_next_actions=self._non_empty_list(self._rollup_recommendations(bundle.product_work_session.rollup_report if bundle.product_work_session else {}), ["Generate or revise the remaining V1 artifacts before finalization."])[:16],
            final_validation_statement="This readiness artifact is explicitly not a final run validation and must not close the run by itself.",
        )

    def _v1_base(
        self,
        bundle: ArtifactSourceBundle,
        *,
        summary: str,
        assumptions: list[str],
        known_gaps: list[str],
        readiness_blockers: list[str],
        readiness_status: str,
    ) -> dict[str, Any]:
        return {
            "artifact_key": bundle.spec.artifact_key,
            "artifact_family": bundle.spec.artifact_family,
            "rendered_filename": bundle.spec.rendered_filename,
            "title": bundle.spec.display_name,
            "summary": summary,
            "source_refs": [ref.model_dump(mode="json") for ref in bundle.source_refs],
            "source_hash": bundle.source_hash,
            "decisions_referenced": [decision.id for decision in bundle.decisions],
            "assumptions": assumptions,
            "open_questions": self._merged_questions(bundle),
            "known_gaps": known_gaps,
            "readiness_status": readiness_status,
            "readiness_blockers": readiness_blockers,
            "generated_from_workflow_action_id": None,
            "generated_from_context_pack_id": None,
            "generated_at": now_utc(),
        }

    def _artifact_payload(self, bundle: ArtifactSourceBundle, artifact_key: str) -> dict[str, Any]:
        artifact = bundle.artifacts_by_key.get(artifact_key)
        if artifact is None or artifact.current_version is None or not artifact.current_version.structured_payload:
            return {}
        return dict(artifact.current_version.structured_payload or {})

    def _artifact_list(self, bundle: ArtifactSourceBundle, artifact_key: str, field_name: str) -> list[str]:
        payload = self._artifact_payload(bundle, artifact_key)
        value = payload.get(field_name)
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if value is None:
            return []
        return [str(value).strip()]

    def _assumptions(self, bundle: ArtifactSourceBundle, *, extra: list[str]) -> list[str]:
        assumptions = [*extra]
        assumptions.extend(f"Gap carried forward: {gap}" for gap in bundle.source_gaps)
        if bundle.marketing_work_session is None:
            assumptions.append("Marketing-specific facts remain assumptions until a dedicated marketing rollup exists.")
        return self._non_empty_list(assumptions, ["Current artifact remains source-bound to the validated Charlotte runtime state."])[:16]

    def _blockers_from_gaps(self, gaps: list[str]) -> list[str]:
        return [gap for gap in gaps if "missing" in gap.lower() or "Artifact is missing" in gap]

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

    def _review_contradictions(self, bundle: ArtifactSourceBundle) -> list[str]:
        values: list[str] = []
        for report in bundle.review_reports:
            payload = report.output_payload or {}
            contradictions = payload.get("contradictions")
            if isinstance(contradictions, list):
                values.extend(str(item).strip() for item in contradictions if str(item).strip())
        return values

    def _review_decision_questions(self, bundle: ArtifactSourceBundle) -> list[str]:
        values: list[str] = []
        for report in bundle.review_reports:
            payload = report.output_payload or {}
            questions = payload.get("decision_questions")
            if isinstance(questions, list):
                values.extend(str(item).strip() for item in questions if str(item).strip())
        return values

    def _quality_signals(self, bundle: ArtifactSourceBundle) -> list[dict[str, Any]]:
        values: list[dict[str, Any]] = []
        for report in bundle.review_reports:
            payload = report.output_payload or {}
            signals = payload.get("quality_signals")
            if isinstance(signals, list):
                values.extend(item for item in signals if isinstance(item, dict))
        return values

    def _merged_questions(self, bundle: ArtifactSourceBundle) -> list[str]:
        review_questions = self._review_decision_questions(bundle)
        missing_elements: list[str] = []
        for report in bundle.review_reports:
            payload = report.output_payload or {}
            values = payload.get("missing_elements")
            if isinstance(values, list):
                missing_elements.extend(str(item).strip() for item in values if str(item).strip())
        questions = [
            *(self._rollup_open_questions(bundle.product_work_session.rollup_report) if bundle.product_work_session else []),
            *(self._rollup_open_questions(bundle.cto_work_session.rollup_report) if bundle.cto_work_session else []),
            *(self._rollup_open_questions(bundle.marketing_work_session.rollup_report) if bundle.marketing_work_session else []),
            *missing_elements,
            *review_questions,
        ]
        return self._non_empty_list(
            questions,
            ["Current sources still expose open questions that must remain visible in the artifact set."],
        )[:16]

    def _merged_risks(self, bundle: ArtifactSourceBundle) -> list[str]:
        risks: list[str] = []
        for report in (
            bundle.product_work_session.rollup_report if bundle.product_work_session else {},
            bundle.cto_work_session.rollup_report if bundle.cto_work_session else {},
            bundle.marketing_work_session.rollup_report if bundle.marketing_work_session else {},
        ):
            values = report.get("risks")
            if isinstance(values, list):
                risks.extend(str(item).strip() for item in values if str(item).strip())
        for report in bundle.review_reports:
            payload = report.output_payload or {}
            values = payload.get("risks")
            if isinstance(values, list):
                risks.extend(str(item).strip() for item in values if str(item).strip())
        return self._non_empty_list(risks, ["Current sources do not yet expose a fully stabilized risk list."])[:16]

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
                return text[:1000]
        return "Current sources do not yet provide a fully stabilized statement for this section."

    def _non_empty_list(self, values: list[str], fallback: list[str]) -> list[str]:
        normalized = [value.strip()[:1000] for value in values if value and value.strip()]
        return normalized or [item[:1000] for item in fallback]
