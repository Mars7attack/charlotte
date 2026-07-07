from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.agents.registry import AgentRegistry
from charlotte.artifacts.idempotency import stable_hash
from charlotte.artifacts.planner import ArtifactGoalPlanner
from charlotte.agents.project_director import (
    PROJECT_DIRECTOR_SLUG,
    ProjectDirectorAgent,
    ensure_project_director_agent,
)
from charlotte.config.settings import Settings
from charlotte.context.broker import ContextBroker
from charlotte.control_plane import ActionDispatcher, RunCoordinator
from charlotte.goals import GoalCreationSpec, GoalEngine, TriggerEngine
from charlotte.graph.checkpoints import GraphCheckpointManager
from charlotte.graph.state import RunGraphState
from charlotte.llm.model_router import ModelRouter
from charlotte.llm.openrouter import OpenRouterClient, OpenRouterProviderError
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    Agent,
    AgentSession,
    AgentSessionStatus,
    CapabilityGrant,
    CapabilityGrantStatus,
    EventType,
    Goal,
    GoalPriority,
    GoalStatus,
    KnowledgeAtom,
    KnowledgeAtomStatus,
    KnowledgeAtomType,
    MetricsSnapshot,
    RoleSnapshot,
    RoleSnapshotRole,
    Run,
    RunStatus,
    SandboxCommand,
    SandboxCommandStatus,
    SandboxSession,
    SandboxSessionStatus,
    SecondBrainUpdate,
    SecondBrainUpdateStatus,
    WorkflowActionStatus,
    WorkflowActionType,
    WorkSessionStatus,
)
from charlotte.persistence.repositories import DecisionRepository, GoalRepository, RoleSnapshotRepository
from charlotte.sandbox.manager import SandboxManager
from charlotte.second_brain.atoms import build_run_candidate
from charlotte.second_brain.store import SecondBrainStore
from charlotte.work_sessions.domain_sessions import DomainSessionService


def now_utc() -> datetime:
    return datetime.now(UTC)


class BaseRunNodes:
    def __init__(self, *, session: Session, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.event_store = EventStore(session)
        self.checkpoints = GraphCheckpointManager(session)
        self.second_brain = SecondBrainStore(settings.second_brain_path)
        self.context_broker = ContextBroker(session, self.event_store, self.second_brain)
        self.model_router = ModelRouter(
            session=session,
            settings=settings,
            event_store=self.event_store,
            client=OpenRouterClient(settings),
        )
        self.agent_registry = AgentRegistry(
            session=session,
            settings=settings,
            event_store=self.event_store,
        )
        self.project_director = ProjectDirectorAgent(settings=settings, model_router=self.model_router)
        self.sandbox_manager = SandboxManager(settings)
        self.goal_repository = GoalRepository(session)
        self.goal_engine = GoalEngine(
            session=session,
            settings=settings,
            event_store=self.event_store,
            repository=self.goal_repository,
        )
        self.trigger_engine = TriggerEngine(
            session=session,
            settings=settings,
            event_store=self.event_store,
            goal_repository=self.goal_repository,
        )
        self.run_coordinator = RunCoordinator(
            session=session,
            settings=settings,
            event_store=self.event_store,
            goal_engine=self.goal_engine,
            goal_repository=self.goal_repository,
        )
        self.action_dispatcher = ActionDispatcher(
            session=session,
            event_store=self.event_store,
            goal_engine=self.goal_engine,
            goal_repository=self.goal_repository,
            settings=settings,
            registry=self.agent_registry,
            model_router=self.model_router,
            context_broker=self.context_broker,
        )
        self.artifact_goal_planner = ArtifactGoalPlanner(session=session, goal_engine=self.goal_engine)
        self.role_snapshot_repository = RoleSnapshotRepository(session)
        self.decision_repository = DecisionRepository(session)
        self.domain_sessions = DomainSessionService(
            session=session,
            settings=settings,
            event_store=self.event_store,
            registry=self.agent_registry,
            model_router=self.model_router,
            context_builder=self.context_broker.builder,
        )

    @staticmethod
    def _model_call_cost(call) -> Decimal:
        raw_cost = call.params.get("response_cost") if isinstance(call.params, dict) else None
        if raw_cost is not None:
            try:
                return Decimal(str(raw_cost))
            except (InvalidOperation, TypeError, ValueError):
                pass
        return Decimal(str(call.cost_estimate or 0))

    def load_run_common(self, state: RunGraphState, *, graph_name: str) -> RunGraphState:
        run = self._require_run(state["run_id"])
        self.agent_registry.load_and_sync(run_id=run.id)
        agent = ensure_project_director_agent(self.session, self.settings)
        self.second_brain.boot()

        run.status = RunStatus.RUNNING
        run.started_at = run.started_at or now_utc()
        self.event_store.append_event(
            run_id=run.id,
            source_type="worker",
            source_id=run.id,
            event_type=EventType.RUN_STARTED,
            summary=f"{graph_name} started.",
            payload={"run_id": run.id, "graph": graph_name},
        )
        self.session.commit()
        return {
            **state,
            "initial_prompt": run.initial_prompt,
            "agent_id": agent.id,
            "events_written": ["run_started"],
        }

    def create_context_pack_for_goal(
        self,
        *,
        run: Run,
        goal: Goal,
        agent_id: str,
        role: str = PROJECT_DIRECTOR_SLUG,
        output_contract: str = "project_director_brief",
    ) -> str:
        pack = self.context_broker.build_task_context_pack(
            run=run,
            goal=goal,
            agent_id=agent_id,
            role=role,
            output_contract=output_contract,
        )
        self.session.commit()
        return pack.id

    def call_project_director_for_goal(self, *, run: Run, goal: Goal, agent_id: str, context_pack_id: str) -> dict[str, str]:
        pack = self._require_context_pack(context_pack_id)
        agent_session = AgentSession(
            run_id=run.id,
            agent_id=agent_id,
            context_pack_id=context_pack_id,
            status=AgentSessionStatus.RUNNING,
            started_at=now_utc(),
            output_contract="project_director_brief",
        )
        self.session.add(agent_session)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_STARTED,
            summary="Project Director agent started.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack_id,
                "agent_id": agent_id,
                "role": PROJECT_DIRECTOR_SLUG,
                "output_contract": "project_director_brief",
            },
        )
        self.session.flush()

        try:
            result = self.project_director.run(
                run_id=run.id,
                goal_id=goal.id,
                agent_id=agent_id,
                agent_session_id=agent_session.id,
                context_pack_id=context_pack_id,
                initial_prompt=run.initial_prompt,
                context_pack=pack.content,
            )
        except OpenRouterProviderError as exc:
            agent_session.status = AgentSessionStatus.FAILED
            agent_session.completed_at = now_utc()
            agent_session.summary = str(exc)
            self.fail_run(
                run_id=run.id,
                goal_id=goal.id,
                reason="openrouter_error",
                error_payload=exc.payload,
            )
            raise
        except Exception as exc:
            agent_session.status = AgentSessionStatus.FAILED
            agent_session.completed_at = now_utc()
            agent_session.summary = str(exc)
            self.fail_run(
                run_id=run.id,
                goal_id=goal.id,
                reason="graph_error",
                error_payload={"message": str(exc)},
            )
            raise

        agent_session.status = AgentSessionStatus.COMPLETED
        agent_session.completed_at = now_utc()
        agent_session.summary = result.content[:1000]
        agent_session.output_payload = {"raw_output": result.content}
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent_session",
            source_id=agent_session.id,
            event_type=EventType.AGENT_SESSION_COMPLETED,
            summary="Project Director agent completed.",
            payload={
                "run_id": run.id,
                "goal_id": goal.id,
                "agent_session_id": agent_session.id,
                "context_pack_id": context_pack_id,
                "agent_id": agent_id,
                "role": PROJECT_DIRECTOR_SLUG,
                "model_call_id": result.model_call_id,
            },
        )
        self.session.commit()
        return {
            "agent_session_id": agent_session.id,
            "model_call_id": result.model_call_id,
            "model_output": result.content,
        }

    def run_sandbox_smoke(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        session_record = SandboxSession(
            run_id=run.id,
            agent_session_id=state.get("agent_session_id"),
            provider=self.settings.sandbox_provider,
            status=SandboxSessionStatus.RUNNING,
            capabilities=["run_shell"],
            config={"provider": self.settings.sandbox_provider},
            started_at=now_utc(),
        )
        self.session.add(session_record)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="sandbox",
            source_id=session_record.id,
            event_type=EventType.SANDBOX_SESSION_STARTED,
            summary="Local sandbox session started.",
            payload={"sandbox_session_id": session_record.id, "provider": self.settings.sandbox_provider},
        )

        capability_grant = CapabilityGrant(
            run_id=run.id,
            agent_session_id=state.get("agent_session_id"),
            requested_capabilities=["run_shell"],
            granted_capabilities=["run_shell"],
            denied_capabilities=[],
            reason="Local sandbox smoke allowlist",
            status=CapabilityGrantStatus.GRANTED,
        )
        self.session.add(capability_grant)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="sandbox",
            source_id=capability_grant.id,
            event_type=EventType.CAPABILITY_GRANT_CREATED,
            summary="Sandbox capability grant persisted.",
            payload={"requested": ["run_shell"], "granted": ["run_shell"]},
        )

        handle = self.sandbox_manager.create_session(session_record.id)
        try:
            result = self.sandbox_manager.run_smoke_command(handle)
            status = SandboxCommandStatus.COMPLETED if result.exit_code == 0 else SandboxCommandStatus.FAILED
            session_record.status = (
                SandboxSessionStatus.COMPLETED if result.exit_code == 0 else SandboxSessionStatus.FAILED
            )
        except Exception as exc:
            result = None
            status = SandboxCommandStatus.FAILED
            session_record.status = SandboxSessionStatus.FAILED
            command_error = str(exc)
        else:
            command_error = None
        finally:
            session_record.ended_at = now_utc()

        allowed_commands = self.settings.sandbox_config.get("allowed_commands", [])
        default_command = " ".join(allowed_commands[0]) if allowed_commands else "sandbox-smoke"
        command = SandboxCommand(
            sandbox_session_id=session_record.id,
            command=default_command,
            status=status,
            exit_code=result.exit_code if result else -1,
            stdout_preview=result.stdout_preview if result else "",
            stderr_preview=result.stderr_preview if result else command_error or "",
            files_changed=result.files_changed if result else [],
            artifacts_created=result.artifacts_created if result else [],
            duration_ms=result.duration_ms if result else None,
        )
        self.session.add(command)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="sandbox",
            source_id=command.id,
            event_type=EventType.SANDBOX_COMMAND_EXECUTED,
            summary="Local sandbox smoke command executed.",
            payload={
                "sandbox_session_id": session_record.id,
                "exit_code": command.exit_code,
                "status": command.status.value,
            },
        )
        self.sandbox_manager.destroy(handle)
        self.session.commit()
        return {**state, "sandbox_session_id": session_record.id, "sandbox_command_id": command.id}

    def write_second_brain_run_atom(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        summary = (state.get("model_output") or "").strip()
        if not summary:
            update = SecondBrainUpdate(
                run_id=run.id,
                status=SecondBrainUpdateStatus.SKIPPED,
                input_atoms=[],
                created_notes=[],
                updated_notes=[],
                skipped_duplicates=[],
                warnings=["empty_summary"],
            )
            self.session.add(update)
            self.session.flush()
            self.event_store.append_event(
                run_id=run.id,
                source_type="second_brain",
                source_id=update.id,
                event_type=EventType.SECOND_BRAIN_UPDATE_SKIPPED,
                summary="Second Brain update skipped because summary was empty.",
                payload={"reason": "empty_summary"},
            )
            self.session.commit()
            return {**state, "second_brain_update_id": update.id}

        candidate = build_run_candidate(
            run_id=run.id,
            run_title=run.title,
            summary=summary[:1200],
            context_pack_id=state.get("context_pack_id"),
            model_call_id=state.get("model_call_id"),
        )
        atom = KnowledgeAtom(
            run_id=run.id,
            source_type="run",
            source_id=run.id,
            atom_type=KnowledgeAtomType.RUN,
            title=candidate.title,
            summary=candidate.summary,
            status=KnowledgeAtomStatus.CANDIDATE,
            tags=candidate.tags,
            payload=candidate.payload,
            created_by_agent_id=state.get("agent_id"),
        )
        self.session.add(atom)
        self.session.flush()

        handoff_lines = [
            f"# {candidate.title}",
            "",
            "## Fait",
            f"- {candidate.summary}",
            "",
            "## En suspens",
            "- Phase 02 etend le Goal Engine reel.",
            "",
            "## Signal",
            f"- Run id: {run.id}",
        ]
        store_result = self.second_brain.update(
            title=candidate.title,
            summary=candidate.summary,
            tags=candidate.tags,
            handoff_lines=handoff_lines,
        )
        update = SecondBrainUpdate(
            run_id=run.id,
            status=SecondBrainUpdateStatus.CREATED,
            input_atoms=[atom.id],
            created_notes=store_result.created_notes,
            updated_notes=store_result.updated_notes,
            skipped_duplicates=[],
            warnings=store_result.warnings,
        )
        self.session.add(update)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="second_brain",
            source_id=atom.id,
            event_type=EventType.KNOWLEDGE_ATOM_CREATED,
            summary="Knowledge atom RUN candidate created.",
            payload={"knowledge_atom_id": atom.id, "status": atom.status.value},
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="second_brain",
            source_id=update.id,
            event_type=EventType.SECOND_BRAIN_UPDATE_CREATED,
            summary="Second Brain local handoff created.",
            payload={"created_notes": store_result.created_notes, "warnings": store_result.warnings},
        )
        self.session.commit()
        return {**state, "knowledge_atom_id": atom.id, "second_brain_update_id": update.id}

    def persist_metrics_snapshot(self, run_id: str, *, extra_payload: dict[str, Any]) -> MetricsSnapshot:
        run = self._require_run(run_id)
        self.session.refresh(run)
        tokens_in = sum(call.input_tokens or 0 for call in run.model_calls)
        tokens_out = sum(call.output_tokens or 0 for call in run.model_calls)
        total_cost = sum((self._model_call_cost(call) for call in run.model_calls), start=Decimal("0"))
        latency_total = sum(call.latency_ms or 0 for call in run.model_calls) or None
        invalid_outputs = [
            agent_session
            for agent_session in run.agent_sessions
            if agent_session.validation_status and agent_session.validation_status.value == "invalid"
        ]
        repair_attempts = sum(agent_session.repair_attempts for agent_session in run.agent_sessions)
        per_agent: dict[str, dict[str, int]] = {}
        for agent_session in run.agent_sessions:
            role = agent_session.agent.role if agent_session.agent is not None else "unknown"
            entry = per_agent.setdefault(
                role,
                {
                    "sessions": 0,
                    "tokens_in": 0,
                    "tokens_out": 0,
                    "cost_estimate": 0.0,
                    "invalid_outputs": 0,
                    "repair_attempts": 0,
                },
            )
            entry["sessions"] += 1
            entry["invalid_outputs"] += (
                1 if agent_session.validation_status and agent_session.validation_status.value == "invalid" else 0
            )
            entry["repair_attempts"] += agent_session.repair_attempts
        for call in run.model_calls:
            role = call.agent_session.agent.role if call.agent_session and call.agent_session.agent is not None else "unknown"
            entry = per_agent.setdefault(
                role,
                {
                    "sessions": 0,
                    "tokens_in": 0,
                    "tokens_out": 0,
                    "cost_estimate": 0.0,
                    "invalid_outputs": 0,
                    "repair_attempts": 0,
                },
            )
            entry["tokens_in"] += call.input_tokens or 0
            entry["tokens_out"] += call.output_tokens or 0
            entry["cost_estimate"] += float(self._model_call_cost(call))

        decisions_by_role: dict[str, int] = {}
        for decision in run.decisions:
            role = decision.owner_agent.role if decision.owner_agent is not None else "unknown"
            decisions_by_role[role] = decisions_by_role.get(role, 0) + 1

        rollups_by_role: dict[str, int] = {}
        for work_session in run.work_sessions:
            role = work_session.owner_agent.role if work_session.owner_agent is not None else "unknown"
            rollups_by_role[role] = rollups_by_role.get(role, 0) + (1 if work_session.rollup_report else 0)

        review_sessions = [session for session in run.agent_sessions if session.output_contract == "review_report"]
        arbitration_sessions = [session for session in run.agent_sessions if session.output_contract == "arbitration_result"]
        artifact_revisions = [
            version
            for artifact in run.artifacts
            for version in artifact.versions
            if getattr(version, "revised_from_version_id", None)
        ]

        snapshot = MetricsSnapshot(
            run_id=run.id,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_estimate=total_cost or None,
            latency_ms=latency_total,
            payload={
                "total_cost_estimate": float(total_cost or 0),
                "model_calls": len(run.model_calls),
                "agent_sessions": len(run.agent_sessions),
                "sandbox_sessions": len(run.sandbox_sessions),
                "knowledge_atoms": len(run.knowledge_atoms),
                "invalid_outputs": len(invalid_outputs),
                "repair_attempts": repair_attempts,
                "reviews": len(review_sessions),
                "discussions": len(run.discussions),
                "discussion_rounds": sum(len(discussion.rounds) for discussion in run.discussions),
                "arbitrations": len(arbitration_sessions),
                "artifact_revisions": len(artifact_revisions),
                "per_agent": per_agent,
                "decisions_by_role": decisions_by_role,
                "rollups_by_role": rollups_by_role,
                "work_session_latency_ms": {
                    work_session.id: int((work_session.ended_at - work_session.started_at).total_seconds() * 1000)
                    for work_session in run.work_sessions
                    if work_session.started_at and work_session.ended_at
                },
                **extra_payload,
            },
        )
        self.session.add(snapshot)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="metrics",
            source_id=snapshot.id,
            event_type=EventType.METRICS_SNAPSHOT_CREATED,
            summary="Run metrics snapshot persisted.",
            payload={
                "tokens_in": tokens_in,
                "tokens_out": tokens_out,
                "cost_estimate": float(total_cost or 0),
                "latency_ms": latency_total,
                **extra_payload,
            },
        )
        self.session.commit()
        return snapshot

    def create_role_snapshot(self, *, run_id: str, role: RoleSnapshotRole, content: dict[str, Any]) -> RoleSnapshot:
        previous = self.role_snapshot_repository.latest_for_role(run_id, role)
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
            payload={"role_snapshot_id": snapshot.id, "role": role.value, "supersedes_snapshot_id": snapshot.supersedes_snapshot_id},
        )
        self.session.commit()
        return snapshot

    def fail_run(
        self,
        *,
        run_id: str,
        goal_id: str | None,
        reason: str,
        error_payload: dict[str, Any],
    ) -> None:
        run = self._require_run(run_id)
        run.status = RunStatus.FAILED
        run.stop_reason = reason
        run.ended_at = now_utc()
        goal_block_error: str | None = None
        if goal_id:
            goal = self._require_goal(goal_id)
            if goal.status != GoalStatus.VALIDATED and goal.status != GoalStatus.BLOCKED:
                try:
                    self.goal_engine.block_goal(
                        goal_id=goal.id,
                        reason=f"Run failed: {reason}",
                        changed_by="graph.fail_run",
                    )
                except Exception as exc:
                    goal_block_error = str(exc)
        self.event_store.append_event(
            run_id=run.id,
            source_type="graph",
            source_id=run.id,
            event_type=EventType.RUN_FAILED,
            summary="Run failed.",
            payload={"reason": reason, "error": error_payload, "goal_block_error": goal_block_error},
        )
        self.session.commit()

    def _require_run(self, run_id: str) -> Run:
        run = self.session.get(Run, run_id)
        if not run:
            raise RuntimeError(f"Run {run_id} not found.")
        return run

    def _require_goal(self, goal_id: str) -> Goal:
        goal = self.session.get(Goal, goal_id)
        if not goal:
            raise RuntimeError(f"Goal {goal_id} not found.")
        return goal

    def _require_global_goal(self, run_id: str) -> Goal:
        goal = self.goal_repository.get_global_goal(run_id)
        if not goal:
            raise RuntimeError(f"No global goal found for run {run_id}.")
        return goal

    def _require_context_pack(self, context_pack_id: str):
        from charlotte.persistence.models import ContextPack

        pack = self.session.get(ContextPack, context_pack_id)
        if not pack:
            raise RuntimeError(f"Context pack {context_pack_id} not found.")
        return pack

    def _agent_id_for_role(self, role: str) -> str:
        agent = self.session.scalar(select(Agent).where(Agent.slug == role))
        if agent is None:
            raise RuntimeError(f"Agent {role} not found in registry sync.")
        return agent.id

    def _extract_candidate_goal_titles(self, model_output: str, initial_prompt: str) -> list[str]:
        titles: list[str] = []
        for raw_line in model_output.splitlines():
            line = raw_line.strip()
            if not line.startswith("- "):
                continue
            candidate = line[2:].strip(" -")
            if not candidate:
                continue
            if candidate.lower().startswith("main risk"):
                continue
            titles.append(candidate[:120])
        if titles:
            return titles[:3]

        prompt_words = " ".join(initial_prompt.split()[:6]).strip()
        prompt_stub = prompt_words or "the initial brief"
        return [
            f"Clarify core scope for {prompt_stub}",
            f"Prepare implementation review for {prompt_stub}",
            f"Document open risks for {prompt_stub}",
        ]


class BootstrapObservableNodes(BaseRunNodes):
    def load_run(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        goal = self._require_global_goal(run.id)
        loaded = self.load_run_common(state, graph_name="bootstrap_observable_run")
        return {**loaded, "goal_id": goal.id}

    def mark_goal_in_progress(self, state: RunGraphState) -> RunGraphState:
        goal = self._require_goal(state["goal_id"])
        if goal.status == GoalStatus.NOT_STARTED:
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.IN_PROGRESS,
                reason="bootstrap_observable_run started",
                changed_by="graph.mark_goal_in_progress",
            )
            self.session.commit()
        return {**state}

    def create_context_pack(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        goal = self._require_goal(state["goal_id"])
        pack_id = self.create_context_pack_for_goal(run=run, goal=goal, agent_id=state["agent_id"])
        return {**state, "context_pack_id": pack_id}

    def call_project_director(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        goal = self._require_goal(state["goal_id"])
        result = self.call_project_director_for_goal(
            run=run,
            goal=goal,
            agent_id=state["agent_id"],
            context_pack_id=state["context_pack_id"],
        )
        return {**state, **result}

    def persist_metrics(self, state: RunGraphState) -> RunGraphState:
        self.persist_metrics_snapshot(
            state["run_id"],
            extra_payload={
                "workflow_actions": 0,
                "triggers": 0,
                "work_sessions": 0,
                "decisions": 0,
                "tool_calls": 0,
            },
        )
        return {**state}

    def finish_run(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        goal = self._require_goal(state["goal_id"])
        run.status = RunStatus.COMPLETED
        run.ended_at = now_utc()
        run.final_summary = state.get("model_output")
        if goal.status != GoalStatus.VALIDATED:
            if goal.status == GoalStatus.IN_PROGRESS:
                self.goal_engine.transition_goal(
                    goal_id=goal.id,
                    new_status=GoalStatus.NEEDS_REVIEW,
                    reason="bootstrap_observable_run ready for validation",
                    changed_by="graph.finish_run",
                )
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.VALIDATED,
                reason="bootstrap_observable_run finished successfully",
                changed_by="graph.finish_run",
            )
        self.event_store.append_event(
            run_id=run.id,
            source_type="graph",
            source_id=run.id,
            event_type=EventType.RUN_COMPLETED,
            summary="Bootstrap observable run completed.",
            payload={"run_id": run.id},
        )
        self.session.commit()
        return {**state}


class GoalControlPlaneNodes(BaseRunNodes):
    def load_run_state(self, state: RunGraphState) -> RunGraphState:
        return self.load_run_common(state, graph_name="goal_control_plane_run")

    def create_or_load_global_goal(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        goal = self.goal_repository.get_global_goal(run.id)
        if goal is None:
            goal = self.goal_engine.create_goal(
                run_id=run.id,
                title="Global goal",
                description=run.global_goal,
                created_by="graph.create_or_load_global_goal",
                priority=GoalPriority.REQUIRED,
                participants=[PROJECT_DIRECTOR_SLUG],
                validation_criteria={"manual_review_required": True},
                owner_agent_id=state["agent_id"],
            )
        if goal.status == GoalStatus.NOT_STARTED:
            self.goal_engine.transition_goal(
                goal_id=goal.id,
                new_status=GoalStatus.IN_PROGRESS,
                reason="goal control plane run started",
                changed_by="graph.create_or_load_global_goal",
            )
        self.session.commit()
        return {**state, "goal_id": goal.id}

    def project_director_decompose_goals(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        goal = self._require_goal(state["goal_id"])
        context_pack_id = self.create_context_pack_for_goal(
            run=run,
            goal=goal,
            agent_id=state["agent_id"],
            role=PROJECT_DIRECTOR_SLUG,
            output_contract="project_director_brief",
        )
        result = self.call_project_director_for_goal(
            run=run,
            goal=goal,
            agent_id=state["agent_id"],
            context_pack_id=context_pack_id,
        )
        goal_titles = self._extract_candidate_goal_titles(result["model_output"], run.initial_prompt)
        return {
            **state,
            "context_pack_id": context_pack_id,
            "project_director_goal_titles": goal_titles,
            **result,
        }

    def persist_child_goals(self, state: RunGraphState) -> RunGraphState:
        parent_goal = self._require_goal(state["goal_id"])
        title_stub = parent_goal.title if parent_goal.title != "Global goal" else "the requested product"
        specs: list[GoalCreationSpec] = [
            GoalCreationSpec(
                title=f"Product discovery scope for {title_stub}",
                description="Launch a Product Work Session to clarify target users, problem framing, MVP scope, non-goals, and product risks.",
                priority=GoalPriority.REQUIRED,
                participants=[PROJECT_DIRECTOR_SLUG, "product_supervisor"],
                validation_criteria={
                    "manual_review_required": True,
                    "phase03": {
                        "domain": "product",
                        "session_type": "product_discovery_scope",
                        "owner_role": "product_supervisor",
                        "subagent_role": "product_scope_agent",
                    },
                },
                blockers=[
                    {
                        "label": "Phase 03 product domain session required",
                        "critical": True,
                        "requires_domain_work": True,
                    }
                ],
                owner_agent_id=self._agent_id_for_role("product_supervisor"),
                initial_status=GoalStatus.IN_PROGRESS,
            ),
            GoalCreationSpec(
                title=f"CTO architecture feasibility for {title_stub}",
                description="Launch a CTO Work Session to propose architecture, stack constraints, complexity, and a test strategy.",
                priority=GoalPriority.REQUIRED,
                participants=[PROJECT_DIRECTOR_SLUG, "cto_supervisor"],
                validation_criteria={
                    "manual_review_required": True,
                    "phase03": {
                        "domain": "cto",
                        "session_type": "cto_architecture_feasibility",
                        "owner_role": "cto_supervisor",
                        "subagent_role": "cto_architecture_agent",
                    },
                },
                blockers=[
                    {
                        "label": "Phase 03 technical domain session required",
                        "critical": True,
                        "requires_domain_work": True,
                    }
                ],
                owner_agent_id=self._agent_id_for_role("cto_supervisor"),
                initial_status=GoalStatus.IN_PROGRESS,
            ),
        ]

        self.goal_engine.create_child_goals(
            parent_goal_id=parent_goal.id,
            specs=specs,
            created_by="graph.persist_child_goals",
        )
        self.session.commit()
        child_goal_ids = [goal.id for goal in self.goal_repository.list_children(parent_goal.id)]
        return {**state, "child_goal_ids": child_goal_ids}

    def evaluate_goals(self, state: RunGraphState) -> RunGraphState:
        parent_goal = self._require_goal(state["goal_id"])
        planning = self.artifact_goal_planner.ensure_goals(run_id=state["run_id"], parent_goal=parent_goal)
        transitions = self.goal_engine.evaluate_run_goals(
            state["run_id"],
            changed_by="graph.evaluate_goals",
        )
        self.session.commit()
        return {
            **state,
            "events_written": [
                *(state.get("events_written") or []),
                f"artifact_goals:{len(planning.created_goal_ids)}",
                f"goal_transitions:{len(transitions)}",
            ],
        }

    def derive_triggers(self, state: RunGraphState) -> RunGraphState:
        result = self.trigger_engine.derive_for_run(state["run_id"])
        self.session.commit()
        return {**state, "trigger_ids": [trigger.id for trigger in result.created]}

    def coordinate_actions(self, state: RunGraphState) -> RunGraphState:
        result = self.run_coordinator.coordinate_run(state["run_id"])
        self.session.commit()
        return {
            **state,
            "workflow_action_ids": [action.id for action in result.created_actions],
        }

    def dispatch_next_action(self, state: RunGraphState) -> RunGraphState:
        max_iterations = int(self.settings.autonomy_config.get("control_plane", {}).get("max_iterations", 4))
        dispatched_ids: list[str] = []
        parent_goal = self.goal_repository.get_global_goal(state["run_id"])
        if parent_goal is not None:
            self.artifact_goal_planner.ensure_goals(run_id=state["run_id"], parent_goal=parent_goal)
        self.goal_engine.evaluate_run_goals(state["run_id"], changed_by="graph.dispatch_next_action.preflight")
        self.trigger_engine.derive_for_run(state["run_id"])
        self.run_coordinator.coordinate_run(state["run_id"])
        self.session.commit()
        for _ in range(max_iterations):
            action = self.action_dispatcher.dispatch_next(state["run_id"])
            if action is None:
                break
            dispatched_ids.append(action.id)
            self.session.commit()
            parent_goal = self.goal_repository.get_global_goal(state["run_id"])
            if parent_goal is not None:
                self.artifact_goal_planner.ensure_goals(run_id=state["run_id"], parent_goal=parent_goal)
            self.goal_engine.evaluate_run_goals(state["run_id"], changed_by="graph.dispatch_next_action")
            self.trigger_engine.derive_for_run(state["run_id"])
            self.run_coordinator.coordinate_run(state["run_id"])
            self.session.commit()

        parent_goal = self.goal_repository.get_global_goal(state["run_id"])
        if parent_goal is not None:
            self.artifact_goal_planner.ensure_goals(run_id=state["run_id"], parent_goal=parent_goal)
        self.goal_engine.evaluate_run_goals(state["run_id"], changed_by="graph.dispatch_next_action.postflight")
        self.trigger_engine.derive_for_run(state["run_id"])
        self.run_coordinator.coordinate_run(state["run_id"])
        self.session.commit()

        pending_actions = [
            action_item
            for action_item in self.run_coordinator.workflow_action_repository.list_by_run(
                state["run_id"],
                status=WorkflowActionStatus.PENDING,
            )
        ]
        if len(pending_actions) == 1 and pending_actions[0].action_type == WorkflowActionType.RUN_FINALIZATION:
            final_action = self.action_dispatcher.dispatch_next(state["run_id"])
            if final_action is not None:
                dispatched_ids.append(final_action.id)
                self.session.commit()
            pending_actions = [
                action_item
                for action_item in self.run_coordinator.workflow_action_repository.list_by_run(
                    state["run_id"],
                    status=WorkflowActionStatus.PENDING,
                )
            ]
        pending_action = pending_actions[0] if pending_actions else None
        has_failed_actions = any(
            action_item.status == WorkflowActionStatus.FAILED
            for action_item in self.run_coordinator.workflow_action_repository.list_by_run(state["run_id"])
        )
        has_open_work_sessions = any(
            work_session.status in {WorkSessionStatus.CREATED, WorkSessionStatus.RUNNING}
            for work_session in self.action_dispatcher.work_session_repository.list_by_run(state["run_id"])
        )
        has_nonterminal_required_goals = any(
            goal.priority == GoalPriority.REQUIRED
            and goal.status not in {GoalStatus.VALIDATED, GoalStatus.REJECTED, GoalStatus.SUPERSEDED, GoalStatus.CANCELLED}
            for goal in self.goal_repository.list_by_run(state["run_id"])
        )
        if pending_action is not None:
            reason = "iteration_limit_reached"
        elif has_failed_actions:
            reason = "failed_actions_present"
        elif has_open_work_sessions:
            reason = "open_work_sessions_present"
        elif has_nonterminal_required_goals:
            reason = "nonterminal_required_goals_present"
        else:
            reason = "actions_drained"
        return {
            **state,
            "workflow_action_ids": dispatched_ids or state.get("workflow_action_ids", []),
            "iteration_count": len(dispatched_ids),
            "control_loop_reason": reason,
        }

    def open_minimal_work_session(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        self.session.refresh(run)
        return {**state, "work_session_ids": [work_session.id for work_session in run.work_sessions]}

    def propose_minimal_decision(self, state: RunGraphState) -> RunGraphState:
        decisions = self.decision_repository.list_by_run(state["run_id"])
        return {**state, "decision_ids": [decision.id for decision in decisions]}

    def update_role_snapshot(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        product_rollups = [
            work_session.rollup_report
            for work_session in run.work_sessions
            if work_session.domain == "product" and work_session.rollup_report
        ]
        cto_rollups = [
            work_session.rollup_report
            for work_session in run.work_sessions
            if work_session.domain == "cto" and work_session.rollup_report
        ]
        marketing_rollups = [
            work_session.rollup_report
            for work_session in run.work_sessions
            if work_session.domain == "marketing" and work_session.rollup_report
        ]
        review_reports = [
            agent_session.output_payload
            for agent_session in run.agent_sessions
            if agent_session.output_contract == "review_report" and agent_session.output_payload
        ]
        pd_snapshot = self.create_role_snapshot(
            run_id=state["run_id"],
            role=RoleSnapshotRole.PROJECT_DIRECTOR,
            content={
                "direction": (state.get("model_output") or "")[:800],
                "decisions_validated": [
                    decision.payload
                    for decision in run.decisions
                    if decision.status.value == "validated"
                ],
                "decisions_proposed": [
                    decision.payload
                    for decision in run.decisions
                    if decision.status.value == "proposed"
                ],
                "constraints": [
                    "Control Plane does not choose product or technical substance.",
                    "Supervisors produce the rollups and proposed decisions.",
                    "Project Director consolidates the latest product, CTO, and marketing signals.",
                ],
                "open_questions": [
                    *(product_rollups[-1].get("open_questions", []) if product_rollups else []),
                    *(cto_rollups[-1].get("open_questions", []) if cto_rollups else []),
                    *(marketing_rollups[-1].get("open_questions", []) if marketing_rollups else []),
                ],
                "blockers": [
                    *(product_rollups[-1].get("blockers", []) if product_rollups else []),
                    *(cto_rollups[-1].get("blockers", []) if cto_rollups else []),
                    *(marketing_rollups[-1].get("blockers", []) if marketing_rollups else []),
                ],
                "references": {
                    "child_goal_ids": state.get("child_goal_ids", []),
                    "context_pack_id": state.get("context_pack_id"),
                    "product_rollups": product_rollups,
                    "cto_rollups": cto_rollups,
                    "marketing_rollups": marketing_rollups,
                    "review_reports": review_reports,
                },
                "obsolete_context_to_ignore": [],
            },
        )
        control_snapshot = self.create_role_snapshot(
            run_id=state["run_id"],
            role=RoleSnapshotRole.CONTROL_PLANE,
            content={
                "trigger_ids": state.get("trigger_ids", []),
                "workflow_action_ids": state.get("workflow_action_ids", []),
                "work_session_ids": state.get("work_session_ids", []),
                "decision_ids": state.get("decision_ids", []),
                "control_loop_reason": state.get("control_loop_reason"),
            },
        )
        return {**state, "role_snapshot_ids": [pd_snapshot.id, control_snapshot.id]}

    def persist_metrics(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        snapshot = self.persist_metrics_snapshot(
            run.id,
            extra_payload={
                "workflow_actions": len(run.workflow_actions),
                "triggers": len(run.triggers),
                "work_sessions": len(run.work_sessions),
                "decisions": len(run.decisions),
                "artifacts": len(run.artifacts),
                "artifact_versions": sum(len(artifact.versions) for artifact in run.artifacts),
                "artifact_generations_skipped": sum(
                    1 for event in run.events if event.event_type == EventType.ARTIFACT_GENERATION_SKIPPED
                ),
                "tool_calls": len(run.tool_calls),
            },
        )
        return {**state, "events_written": [*(state.get("events_written") or []), snapshot.id]}

    def finish_or_pause_control_loop(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        run.final_summary = state.get("model_output")
        run.stop_reason = state.get("control_loop_reason")

        event_type = (
            EventType.CONTROL_LOOP_PAUSED
            if state.get("control_loop_reason") in {
                "iteration_limit_reached",
                "failed_actions_present",
                "open_work_sessions_present",
                "nonterminal_required_goals_present",
            }
            else EventType.CONTROL_LOOP_COMPLETED
        )
        if event_type == EventType.CONTROL_LOOP_PAUSED:
            run.status = RunStatus.RUNNING
            run.ended_at = None
        else:
            run.status = RunStatus.COMPLETED
            run.ended_at = now_utc()
        summary = (
            "Goal control plane loop paused after reaching the iteration limit."
            if event_type == EventType.CONTROL_LOOP_PAUSED
            else "Goal control plane loop completed."
        )
        self.event_store.append_event(
            run_id=run.id,
            source_type="graph",
            source_id=run.id,
            event_type=event_type,
            summary=summary,
            payload={
                "run_id": run.id,
                "workflow_action_ids": state.get("workflow_action_ids", []),
                "work_session_ids": state.get("work_session_ids", []),
                "decision_ids": state.get("decision_ids", []),
                "stop_reason": run.stop_reason,
            },
        )
        self.session.commit()
        if event_type == EventType.CONTROL_LOOP_PAUSED:
            return {
                **state,
                "checkpoint_resume_from_node": "dispatch_next_action",
            }
        return {**state}
