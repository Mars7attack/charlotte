from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.agents.base import StructuredAgentRunner
from charlotte.agents.registry import AgentRegistry
from charlotte.artifacts.idempotency import stable_hash
from charlotte.agents.subagents.cto_architecture import CTOArchitectureSubagent
from charlotte.agents.subagents.product_scope import ProductScopeSubagent
from charlotte.agents.supervisors.cto import CTOSupervisorAgent, CTOSupervisorResult
from charlotte.agents.supervisors.marketing import MarketingSupervisorAgent, MarketingSupervisorResult
from charlotte.agents.supervisors.product import ProductSupervisorAgent, ProductSupervisorResult
from charlotte.agents.supervisors.review import ReviewSupervisorAgent, ReviewSupervisorResult
from charlotte.config.settings import Settings
from charlotte.context.domain_packs import DomainContextBuilder
from charlotte.contracts.decisions import DecisionPacket
from charlotte.contracts.validation import OutputContractValidator
from charlotte.llm.model_router import ModelRouter
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    Decision,
    DecisionStatus,
    DecisionType,
    EventType,
    Goal,
    RoleSnapshot,
    RoleSnapshotRole,
    Run,
    WorkSession,
    WorkSessionStatus,
)


def now_utc() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class DomainWorkBlueprint:
    session_type: str
    domain: str
    owner_role: str
    subagent_role: str | None


@dataclass(slots=True)
class DomainWorkSessionResult:
    work_session: WorkSession
    rollup_report: dict[str, Any]
    decision_ids: list[str]
    agent_session_ids: list[str]
    role_snapshot_id: str | None


class DomainSessionService:
    def __init__(
        self,
        *,
        session: Session,
        settings: Settings,
        event_store: EventStore,
        registry: AgentRegistry,
        model_router: ModelRouter,
        context_builder: DomainContextBuilder,
    ) -> None:
        self.session = session
        self.settings = settings
        self.event_store = event_store
        self.registry = registry
        self.model_router = model_router
        self.context_builder = context_builder
        self.validator = OutputContractValidator()
        self.runner = StructuredAgentRunner(
            session=session,
            settings=settings,
            registry=registry,
            event_store=event_store,
            model_router=model_router,
            validator=self.validator,
        )
        self.product_supervisor = ProductSupervisorAgent(self.runner)
        self.cto_supervisor = CTOSupervisorAgent(self.runner)
        self.marketing_supervisor = MarketingSupervisorAgent(self.runner)
        self.review_supervisor = ReviewSupervisorAgent(self.runner)
        self.product_scope_subagent = ProductScopeSubagent(self.runner)
        self.cto_architecture_subagent = CTOArchitectureSubagent(self.runner)

    def resolve_blueprint(self, goal: Goal) -> DomainWorkBlueprint:
        phase03 = goal.validation_criteria.get("phase03")
        phase06 = goal.validation_criteria.get("phase06_work_session")
        blueprint_payload = phase06 if isinstance(phase06, dict) else phase03
        if not isinstance(blueprint_payload, dict):
            raise RuntimeError(f"Goal {goal.id} is missing work-session metadata.")
        return DomainWorkBlueprint(
            session_type=str(blueprint_payload.get("session_type") or "").strip(),
            domain=str(blueprint_payload.get("domain") or "").strip(),
            owner_role=str(blueprint_payload.get("owner_role") or "").strip(),
            subagent_role=str(blueprint_payload.get("subagent_role") or "").strip() or None,
        )

    def run_domain_work_session(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action_id: str,
        work_session: WorkSession,
    ) -> DomainWorkSessionResult:
        blueprint = self.resolve_blueprint(goal)
        owner_agent = self._require_agent(blueprint.owner_role)
        context_pack = self.context_builder.build_task_pack(
            run=run,
            goal=goal,
            agent_id=owner_agent.id,
            role=blueprint.owner_role,
            output_contract="supervisor_rollup_report",
        )
        work_session.input_context_pack_id = context_pack.id
        work_session.session_type = blueprint.session_type
        work_session.domain = blueprint.domain
        self.event_store.append_event(
            run_id=run.id,
            source_type="work_session",
            source_id=work_session.id,
            event_type=EventType.DOMAIN_WORK_SESSION_STARTED,
            summary=f"Domain work session started for {blueprint.owner_role}.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action_id,
                "work_session_id": work_session.id,
                "context_pack_id": context_pack.id,
                "agent_id": owner_agent.id,
                "role": blueprint.owner_role,
                "session_type": blueprint.session_type,
                "domain": blueprint.domain,
            },
        )

        subagent_report: dict[str, Any] | None = None
        agent_session_ids: list[str] = []
        if blueprint.subagent_role and self.registry.require(blueprint.subagent_role).enabled:
            subagent_report, subagent_session_id = self._run_subagent(
                blueprint=blueprint,
                run=run,
                goal=goal,
                workflow_action_id=workflow_action_id,
                work_session=work_session,
                context_pack_id=context_pack.id,
                context_pack_content=context_pack.content,
            )
            agent_session_ids.append(subagent_session_id)

        if blueprint.owner_role == "product_supervisor":
            result = self.product_supervisor.run(
                run_id=run.id,
                goal_id=goal.id,
                work_session_id=work_session.id,
                workflow_action_id=workflow_action_id,
                context_pack_id=context_pack.id,
                initial_prompt=run.initial_prompt,
                context_pack_content=context_pack.content,
                subagent_report=subagent_report,
                session_type=blueprint.session_type,
            )
            role_snapshot_role = RoleSnapshotRole.PRODUCT_SUPERVISOR
        elif blueprint.owner_role == "cto_supervisor":
            result = self.cto_supervisor.run(
                run_id=run.id,
                goal_id=goal.id,
                work_session_id=work_session.id,
                workflow_action_id=workflow_action_id,
                context_pack_id=context_pack.id,
                initial_prompt=run.initial_prompt,
                context_pack_content=context_pack.content,
                subagent_report=subagent_report,
                session_type=blueprint.session_type,
            )
            role_snapshot_role = RoleSnapshotRole.CTO_SUPERVISOR
        elif blueprint.owner_role == "marketing_supervisor":
            result = self.marketing_supervisor.run(
                run_id=run.id,
                goal_id=goal.id,
                work_session_id=work_session.id,
                workflow_action_id=workflow_action_id,
                context_pack_id=context_pack.id,
                initial_prompt=run.initial_prompt,
                context_pack_content=context_pack.content,
                session_type=blueprint.session_type,
            )
            role_snapshot_role = RoleSnapshotRole.MARKETING_SUPERVISOR
        else:
            raise RuntimeError(f"Unsupported domain supervisor role: {blueprint.owner_role}")

        decision_packets = self._ensure_decision_packets(
            decision_packets=result.decision_packets,
            report=result.report,
            goal=goal,
            owner_role=blueprint.owner_role,
            domain=blueprint.domain,
        )
        result.report["decisions_proposed"] = [packet.model_dump(mode="json") for packet in decision_packets]
        agent_session_ids.append(result.execution.agent_session.id)
        work_session.summary = self._work_session_summary(result.report)
        work_session.rollup_report = result.report
        work_session.status = WorkSessionStatus.COMPLETED
        work_session.ended_at = now_utc()

        decision_ids = self.persist_decision_packets(
            decision_packets=decision_packets,
            run=run,
            goal=goal,
            workflow_action_id=workflow_action_id,
            source_agent_session_id=result.execution.agent_session.id,
            source_work_session_id=work_session.id,
            fallback_owner_role=blueprint.owner_role,
        )
        role_snapshot = self.create_role_snapshot(
            run_id=run.id,
            role=role_snapshot_role,
            content={
                "direction": result.report.get("synthesis"),
                "decisions_validated": [],
                "decisions_proposed": [packet.model_dump(mode="json") for packet in decision_packets],
                "constraints": goal.validation_criteria,
                "open_questions": result.report.get("open_questions", []),
                "blockers": result.report.get("blockers", []),
                "references": {
                    "work_session_id": work_session.id,
                    "context_pack_id": context_pack.id,
                    "agent_session_ids": agent_session_ids,
                },
                "obsolete_context_to_ignore": [],
            },
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="work_session",
            source_id=work_session.id,
            event_type=EventType.DOMAIN_WORK_SESSION_COMPLETED,
            summary=f"Domain work session completed for {blueprint.owner_role}.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "workflow_action_id": workflow_action_id,
                "work_session_id": work_session.id,
                "context_pack_id": context_pack.id,
                "agent_id": owner_agent.id,
                "role": blueprint.owner_role,
                "session_type": blueprint.session_type,
                "domain": blueprint.domain,
                "decision_ids": decision_ids,
                "agent_session_ids": agent_session_ids,
            },
        )
        return DomainWorkSessionResult(
            work_session=work_session,
            rollup_report=result.report,
            decision_ids=decision_ids,
            agent_session_ids=agent_session_ids,
            role_snapshot_id=role_snapshot.id if role_snapshot else None,
        )

    def _ensure_decision_packets(
        self,
        *,
        decision_packets: list[DecisionPacket],
        report: dict[str, Any],
        goal: Goal,
        owner_role: str,
        domain: str,
    ) -> list[DecisionPacket]:
        if decision_packets:
            return decision_packets
        synthesis = str(report.get("synthesis") or report.get("summary") or goal.description).strip()
        recommended_next_action = str(report.get("recommended_next_action") or "review_task").strip()
        risks = [str(item).strip() for item in report.get("risks", []) if str(item).strip()]
        title = (
            f"Define MVP scope for {goal.title}"
            if domain == "product"
            else (
                f"Confirm technical baseline for {goal.title}"
                if domain == "cto"
                else f"Clarify marketing direction for {goal.title}"
            )
        )
        description = (
            synthesis[:1800]
            if synthesis
            else goal.description
        )
        rationale = (
            f"{synthesis[:2000]} Next recommended action: {recommended_next_action}"
            if synthesis
            else f"Validated rollup completed for {goal.title}. Next action: {recommended_next_action}"
        )
        if domain == "product":
            impacted_artifacts = ["product_scope_rollup"]
            decision_type = "product"
        elif domain == "cto":
            impacted_artifacts = ["technical_feasibility_rollup"]
            decision_type = "technical"
        else:
            impacted_artifacts = ["marketing_rollup"]
            decision_type = "marketing"
        return [
            DecisionPacket(
                title=title[:180],
                description=description[:2000],
                decision_type=decision_type,
                status="proposed",
                owner=owner_role,
                rationale=rationale[:3000],
                alternatives_considered=[],
                risks=risks[:10],
                impacted_artifacts=impacted_artifacts,
                impacted_goals=[goal.id],
                supersedes_decision_id=None,
            )
        ]

    def run_review_action(
        self,
        *,
        run: Run,
        goal: Goal,
        workflow_action_id: str,
    ) -> ReviewSupervisorResult:
        review_agent = self._require_agent("review_supervisor")
        product_rollup = self._latest_rollup_for_domain(run.id, "product")
        cto_rollup = self._latest_rollup_for_domain(run.id, "cto")
        subagent_reports = self._recent_subagent_reports(run.id)
        proposed_decisions = self.session.scalars(
            select(Decision).where(Decision.run_id == run.id, Decision.status == DecisionStatus.PROPOSED)
        ).all()
        context_pack = self.context_builder.build_supervisor_review_pack(
            run=run,
            goal=goal,
            agent_id=review_agent.id,
            role="review_supervisor",
            product_rollup=product_rollup,
            cto_rollup=cto_rollup,
            subagent_reports=subagent_reports,
            proposed_decisions=proposed_decisions,
        )
        result = self.review_supervisor.run(
            run_id=run.id,
            goal_id=goal.id,
            workflow_action_id=workflow_action_id,
            context_pack_id=context_pack.id,
            context_pack_content=context_pack.content,
            review_inputs={
                "product_rollup": product_rollup,
                "cto_rollup": cto_rollup,
                "subagent_reports": subagent_reports,
                "proposed_decisions": [decision.payload for decision in proposed_decisions],
            },
        )
        self.create_role_snapshot(
            run_id=run.id,
            role=RoleSnapshotRole.REVIEW_SUPERVISOR,
            content={
                "direction": result.report.get("final_recommendation"),
                "decisions_validated": [],
                "decisions_proposed": [decision.payload for decision in proposed_decisions],
                "constraints": goal.validation_criteria,
                "open_questions": result.report.get("missing_elements", []),
                "blockers": result.report.get("contradictions", []),
                "references": {"context_pack_id": context_pack.id, "review_agent_session_id": result.execution.agent_session.id},
                "obsolete_context_to_ignore": [],
            },
        )
        return result

    def persist_decision_packets(
        self,
        *,
        decision_packets: list[DecisionPacket],
        run: Run,
        goal: Goal,
        workflow_action_id: str,
        source_agent_session_id: str,
        source_work_session_id: str,
        fallback_owner_role: str,
    ) -> list[str]:
        decision_ids: list[str] = []
        for packet in decision_packets:
            owner_agent = self._require_agent(packet.owner if self.registry.get(packet.owner) else fallback_owner_role)
            decision = Decision(
                run_id=run.id,
                workflow_action_id=workflow_action_id,
                goal_id=goal.id,
                source_agent_session_id=source_agent_session_id,
                source_work_session_id=source_work_session_id,
                title=packet.title,
                description=packet.description,
                status=DecisionStatus(packet.status),
                decision_type=DecisionType(packet.decision_type),
                owner_agent_id=owner_agent.id,
                rationale=packet.rationale,
                alternatives_considered=packet.alternatives_considered,
                payload={
                    "schema_name": packet.schema_name,
                    "schema_version": packet.schema_version,
                    "contract_version": packet.contract_version,
                    "owner": packet.owner,
                    "risks": packet.risks,
                    "impacted_artifacts": packet.impacted_artifacts,
                    "impacted_goals": packet.impacted_goals or [goal.id],
                },
                supersedes_decision_id=packet.supersedes_decision_id,
            )
            self.session.add(decision)
            self.session.flush()
            self.event_store.append_event(
                run_id=run.id,
                source_type="decision",
                source_id=decision.id,
                event_type=EventType.DECISION_PROPOSED,
                summary=f"Decision proposed by {fallback_owner_role}.",
                payload={
                    "run_id": run.id,
                    "goal_id": goal.id,
                    "workflow_action_id": workflow_action_id,
                    "work_session_id": source_work_session_id,
                    "agent_session_id": source_agent_session_id,
                    "context_pack_id": None,
                    "agent_id": owner_agent.id,
                    "role": fallback_owner_role,
                    "decision_id": decision.id,
                    "decision_type": decision.decision_type.value,
                },
            )
            decision_ids.append(decision.id)
        return decision_ids

    def create_role_snapshot(
        self,
        *,
        run_id: str,
        role: RoleSnapshotRole,
        content: dict[str, Any],
    ) -> RoleSnapshot:
        previous = self.session.scalar(
            select(RoleSnapshot)
            .where(RoleSnapshot.run_id == run_id, RoleSnapshot.role == role)
            .order_by(RoleSnapshot.created_at.desc(), RoleSnapshot.id.desc())
        )
        source_hash = stable_hash(content)
        if previous is not None:
            previous.is_current = False
            previous.superseded_at = now_utc()
            self.event_store.append_event(
                run_id=run_id,
                source_type="role_snapshot",
                source_id=previous.id,
                event_type=EventType.ROLE_SNAPSHOT_SUPERSEDED,
                summary=f"Role snapshot superseded for {role.value}.",
                payload={"role_snapshot_id": previous.id, "role": role.value},
            )
        snapshot = RoleSnapshot(
            run_id=run_id,
            role=role,
            content=content,
            source_refs=[],
            source_hash=source_hash,
            contract_version="phase07.v1",
            is_current=True,
            token_estimate=max(1, len(str(content)) // 4),
            supersedes_snapshot_id=previous.id if previous else None,
        )
        self.session.add(snapshot)
        self.session.flush()
        self.event_store.append_event(
            run_id=run_id,
            source_type="role_snapshot",
            source_id=snapshot.id,
            event_type=EventType.ROLE_SNAPSHOT_CREATED,
            summary=f"Role snapshot created for {role.value}.",
            payload={
                "role_snapshot_id": snapshot.id,
                "role": role.value,
                "supersedes_snapshot_id": snapshot.supersedes_snapshot_id,
            },
        )
        return snapshot

    def _run_subagent(
        self,
        *,
        blueprint: DomainWorkBlueprint,
        run: Run,
        goal: Goal,
        workflow_action_id: str,
        work_session: WorkSession,
        context_pack_id: str,
        context_pack_content: str,
    ) -> tuple[dict[str, Any], str]:
        if blueprint.subagent_role == "product_scope_agent":
            result = self.product_scope_subagent.run(
                run_id=run.id,
                goal_id=goal.id,
                work_session_id=work_session.id,
                workflow_action_id=workflow_action_id,
                context_pack_id=context_pack_id,
                context_pack_content=context_pack_content,
                initial_prompt=run.initial_prompt,
                session_type=blueprint.session_type,
            )
        elif blueprint.subagent_role == "cto_architecture_agent":
            result = self.cto_architecture_subagent.run(
                run_id=run.id,
                goal_id=goal.id,
                work_session_id=work_session.id,
                workflow_action_id=workflow_action_id,
                context_pack_id=context_pack_id,
                context_pack_content=context_pack_content,
                initial_prompt=run.initial_prompt,
                session_type=blueprint.session_type,
            )
        else:
            raise RuntimeError(f"Unsupported subagent role: {blueprint.subagent_role}")
        return result.report, result.execution.agent_session.id

    def _latest_rollup_for_domain(self, run_id: str, domain: str) -> dict[str, Any] | None:
        session = self.session.scalar(
            select(WorkSession)
            .where(WorkSession.run_id == run_id, WorkSession.domain == domain)
            .order_by(WorkSession.created_at.desc(), WorkSession.id.desc())
        )
        return session.rollup_report if session and session.rollup_report else None

    def _recent_subagent_reports(self, run_id: str) -> list[dict[str, Any]]:
        from charlotte.persistence.models import AgentSession

        sessions = self.session.scalars(
            select(AgentSession)
            .where(AgentSession.run_id == run_id, AgentSession.output_contract == "subagent_report")
            .order_by(AgentSession.created_at.desc())
            .limit(4)
        ).all()
        return [session.output_payload for session in sessions if session.output_payload]

    def _require_agent(self, role: str) -> Agent:
        agent = self.session.scalar(select(Agent).where(Agent.slug == role))
        if agent is None:
            raise RuntimeError(f"Agent {role} not synchronized in database.")
        return agent

    def _work_session_summary(self, report: dict[str, Any]) -> str:
        if isinstance(report.get("synthesis"), str) and report["synthesis"].strip():
            return report["synthesis"][:1000]
        return "Domain work session completed."
