from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.artifacts.contracts import ARTIFACT_SPECS
from charlotte.goals.engine import GoalCreationSpec, GoalEngine
from charlotte.persistence.models import Agent, Goal, GoalPriority, GoalStatus, Run, WorkSession, WorkSessionStatus


@dataclass(slots=True)
class ArtifactGoalPlanningResult:
    created_goal_ids: list[str]


class ArtifactGoalPlanner:
    def __init__(self, *, session: Session, goal_engine: GoalEngine) -> None:
        self.session = session
        self.goal_engine = goal_engine

    def ensure_goals(self, *, run_id: str, parent_goal: Goal) -> ArtifactGoalPlanningResult:
        if not self._sources_ready(run_id):
            return ArtifactGoalPlanningResult(created_goal_ids=[])

        existing_titles = {goal.title for goal in parent_goal.child_goals}
        specs: list[GoalCreationSpec] = []
        phase06_enabled = self._phase06_enabled(run_id)
        marketing_goal_title = "Marketing positioning plan for the requested product"
        if phase06_enabled and marketing_goal_title not in existing_titles:
            specs.append(
                GoalCreationSpec(
                    title=marketing_goal_title,
                    description="Launch a Marketing Work Session to clarify target segments, positioning, messaging, acquisition ideas, and marketing risks.",
                    priority=GoalPriority.REQUIRED,
                    participants=["project_director", "marketing_supervisor"],
                    validation_criteria={
                        "manual_review_required": True,
                        "phase06_work_session": {
                            "domain": "marketing",
                            "session_type": "marketing_positioning_plan",
                            "owner_role": "marketing_supervisor",
                        },
                    },
                    blockers=[
                        {
                            "label": "Phase 06 marketing domain session required",
                            "critical": True,
                            "requires_domain_work": True,
                        }
                    ],
                    owner_agent_id=self._agent_id_for_role("marketing_supervisor"),
                    initial_status=GoalStatus.IN_PROGRESS,
                )
            )
        for artifact_spec in ARTIFACT_SPECS:
            if artifact_spec.artifact_key == "07_final_report":
                continue
            if (
                artifact_spec.artifact_family == "v1"
                or artifact_spec.artifact_key == "final_report_readiness"
            ) and not phase06_enabled:
                continue
            if artifact_spec.goal_title in existing_titles:
                continue
            criteria_key = "phase04_artifact" if artifact_spec.artifact_family == "phase04" else "phase06_artifact"
            specs.append(
                GoalCreationSpec(
                    title=artifact_spec.goal_title,
                    description=artifact_spec.description,
                    priority=GoalPriority.REQUIRED,
                    participants=["project_director", artifact_spec.owner_role, "review_supervisor"],
                    validation_criteria={
                        "manual_review_required": True,
                        criteria_key: {
                            "artifact_key": artifact_spec.artifact_key,
                            "canonical_key": artifact_spec.canonical_key,
                            "artifact_family": artifact_spec.artifact_family,
                            "artifact_type": artifact_spec.artifact_type,
                            "contract_name": artifact_spec.contract_name,
                            "owner_role": artifact_spec.owner_role,
                            "rendered_filename": artifact_spec.rendered_filename,
                            "contract_version": "1.0",
                        },
                    },
                    blockers=[{"label": f"Artifact generation pending for {artifact_spec.artifact_key}", "critical": True}],
                    owner_agent_id=self._agent_id_for_role(artifact_spec.owner_role),
                    initial_status=GoalStatus.IN_PROGRESS,
                )
            )
        if not specs:
            return ArtifactGoalPlanningResult(created_goal_ids=[])
        created = self.goal_engine.create_child_goals(
            parent_goal_id=parent_goal.id,
            specs=specs,
            created_by="artifacts.planner",
        )
        return ArtifactGoalPlanningResult(created_goal_ids=[goal.id for goal in created])

    def _sources_ready(self, run_id: str) -> bool:
        completed_domains = {
            work_session.domain
            for work_session in self.session.scalars(select(WorkSession).where(WorkSession.run_id == run_id)).all()
            if work_session.status == WorkSessionStatus.COMPLETED and work_session.rollup_report and work_session.domain
        }
        return {"product", "cto"}.issubset(completed_domains)

    def _phase06_enabled(self, run_id: str) -> bool:
        run = self.session.get(Run, run_id)
        if run is None or not isinstance(run.config, dict):
            return False
        raw_phase = str(run.config.get("phase") or "").strip()
        return raw_phase >= "06"

    def _agent_id_for_role(self, role: str) -> str | None:
        agent = self.session.scalar(select(Agent).where(Agent.slug == role))
        return agent.id if agent is not None else None
