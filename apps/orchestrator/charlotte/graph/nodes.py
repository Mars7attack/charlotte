from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from charlotte.agents.project_director import (
    PROJECT_DIRECTOR_SLUG,
    ProjectDirectorAgent,
    ensure_project_director_agent,
)
from charlotte.config.settings import Settings
from charlotte.context.broker import ContextBroker
from charlotte.graph.state import RunGraphState
from charlotte.llm.model_router import ModelRouter
from charlotte.llm.openrouter import OpenRouterClient, OpenRouterProviderError
from charlotte.persistence.event_store import EventStore
from charlotte.persistence.models import (
    AgentSession,
    AgentSessionStatus,
    CapabilityGrant,
    CapabilityGrantStatus,
    EventType,
    Goal,
    GoalStatus,
    GoalStatusHistory,
    KnowledgeAtom,
    KnowledgeAtomStatus,
    KnowledgeAtomType,
    MetricsSnapshot,
    Run,
    RunStatus,
    SandboxCommand,
    SandboxCommandStatus,
    SandboxSession,
    SandboxSessionStatus,
    SecondBrainUpdate,
    SecondBrainUpdateStatus,
)
from charlotte.sandbox.manager import SandboxManager
from charlotte.second_brain.atoms import build_run_candidate
from charlotte.second_brain.store import SecondBrainStore


def now_utc() -> datetime:
    return datetime.now(UTC)


class BootstrapObservableNodes:
    def __init__(self, *, session: Session, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.event_store = EventStore(session)
        self.second_brain = SecondBrainStore(settings.second_brain_path)
        self.context_broker = ContextBroker(session, self.event_store, self.second_brain)
        self.model_router = ModelRouter(
            session=session,
            settings=settings,
            event_store=self.event_store,
            client=OpenRouterClient(settings),
        )
        self.project_director = ProjectDirectorAgent(settings=settings, model_router=self.model_router)
        self.sandbox_manager = SandboxManager(settings)

    def load_run(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        goal = self._require_global_goal(run.id)
        agent = ensure_project_director_agent(self.session, self.settings)
        self.second_brain.boot()

        run.status = RunStatus.RUNNING
        run.started_at = run.started_at or now_utc()
        self.event_store.append_event(
            run_id=run.id,
            source_type="worker",
            source_id=run.id,
            event_type=EventType.RUN_STARTED,
            summary="Bootstrap observable run started.",
            payload={"run_id": run.id, "graph": "bootstrap_observable_run"},
        )
        self.session.commit()
        return {
            **state,
            "goal_id": goal.id,
            "initial_prompt": run.initial_prompt,
            "agent_id": agent.id,
            "events_written": ["run_started"],
        }

    def mark_goal_in_progress(self, state: RunGraphState) -> RunGraphState:
        goal = self._require_goal(state["goal_id"])
        previous_status = goal.status
        goal.status = GoalStatus.IN_PROGRESS
        history = GoalStatusHistory(
            goal_id=goal.id,
            previous_status=previous_status,
            new_status=GoalStatus.IN_PROGRESS,
            reason="bootstrap_observable_run started",
            changed_by="graph.mark_goal_in_progress",
        )
        self.session.add(history)
        self.event_store.append_event(
            run_id=goal.run_id,
            source_type="goal",
            source_id=goal.id,
            event_type=EventType.GOAL_STATUS_CHANGED,
            summary="Global goal moved to in_progress.",
            payload={
                "goal_id": goal.id,
                "previous_status": previous_status.value,
                "new_status": goal.status.value,
            },
        )
        self.session.commit()
        return {**state}

    def create_context_pack(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        goal = self._require_goal(state["goal_id"])
        pack = self.context_broker.build_task_context_pack(run=run, goal=goal, agent_id=state["agent_id"])
        self.session.commit()
        return {**state, "context_pack_id": pack.id}

    def call_project_director(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        pack = self._require_context_pack(state["context_pack_id"])
        agent_session = AgentSession(
            run_id=run.id,
            agent_id=state["agent_id"],
            status=AgentSessionStatus.RUNNING,
            started_at=now_utc(),
        )
        self.session.add(agent_session)
        self.session.flush()
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent",
            source_id=agent_session.id,
            event_type=EventType.AGENT_STARTED,
            summary="Project Director agent started.",
            payload={"agent_session_id": agent_session.id, "agent_slug": PROJECT_DIRECTOR_SLUG},
        )
        self.session.flush()

        try:
            result = self.project_director.run(
                run_id=run.id,
                agent_id=state["agent_id"],
                agent_session_id=agent_session.id,
                initial_prompt=run.initial_prompt,
                context_pack=pack.content,
            )
        except OpenRouterProviderError as exc:
            agent_session.status = AgentSessionStatus.FAILED
            agent_session.completed_at = now_utc()
            agent_session.summary = str(exc)
            self.fail_run(
                run_id=run.id,
                goal_id=state["goal_id"],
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
                goal_id=state["goal_id"],
                reason="graph_error",
                error_payload={"message": str(exc)},
            )
            raise

        agent_session.status = AgentSessionStatus.COMPLETED
        agent_session.completed_at = now_utc()
        agent_session.summary = result.content[:1000]
        self.event_store.append_event(
            run_id=run.id,
            source_type="agent",
            source_id=agent_session.id,
            event_type=EventType.AGENT_COMPLETED,
            summary="Project Director agent completed.",
            payload={"agent_session_id": agent_session.id, "model_call_id": result.model_call_id},
        )
        self.session.commit()
        return {
            **state,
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
            reason="Phase 01 local sandbox smoke allowlist",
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

        command = SandboxCommand(
            sandbox_session_id=session_record.id,
            command=" ".join(self.settings.sandbox_config.get("allowed_commands", [])[0]),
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

    def persist_metrics(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        tokens_in = sum(call.input_tokens or 0 for call in run.model_calls)
        tokens_out = sum(call.output_tokens or 0 for call in run.model_calls)
        latency_total = sum(call.latency_ms or 0 for call in run.model_calls) or None
        snapshot = MetricsSnapshot(
            run_id=run.id,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_total,
            payload={
                "model_calls": len(run.model_calls),
                "sandbox_sessions": len(run.sandbox_sessions),
                "knowledge_atoms": len(run.knowledge_atoms),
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
            payload={"tokens_in": tokens_in, "tokens_out": tokens_out, "latency_ms": latency_total},
        )
        self.session.commit()
        return {**state}

    def finish_run(self, state: RunGraphState) -> RunGraphState:
        run = self._require_run(state["run_id"])
        goal = self._require_goal(state["goal_id"])
        run.status = RunStatus.COMPLETED
        run.ended_at = now_utc()
        run.final_summary = state.get("model_output")
        goal_previous_status = goal.status
        goal.status = GoalStatus.VALIDATED
        goal.validated_at = now_utc()
        history = GoalStatusHistory(
            goal_id=goal.id,
            previous_status=goal_previous_status,
            new_status=GoalStatus.VALIDATED,
            reason="bootstrap_observable_run finished successfully",
            changed_by="graph.finish_run",
        )
        self.session.add(history)
        self.event_store.append_event(
            run_id=run.id,
            source_type="goal",
            source_id=goal.id,
            event_type=EventType.GOAL_STATUS_CHANGED,
            summary="Global goal validated.",
            payload={
                "goal_id": goal.id,
                "previous_status": goal_previous_status.value,
                "new_status": GoalStatus.VALIDATED.value,
            },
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
        if goal_id:
            goal = self._require_goal(goal_id)
            if goal.status != GoalStatus.VALIDATED:
                previous_status = goal.status
                goal.status = GoalStatus.BLOCKED
                self.session.add(
                    GoalStatusHistory(
                        goal_id=goal.id,
                        previous_status=previous_status,
                        new_status=GoalStatus.BLOCKED,
                        reason=f"Run failed: {reason}",
                        changed_by="graph.fail_run",
                    )
                )
                self.event_store.append_event(
                    run_id=run.id,
                    source_type="goal",
                    source_id=goal.id,
                    event_type=EventType.GOAL_STATUS_CHANGED,
                    summary="Global goal blocked because the run failed.",
                    payload={"previous_status": previous_status.value, "new_status": GoalStatus.BLOCKED.value},
                )
        self.event_store.append_event(
            run_id=run.id,
            source_type="graph",
            source_id=run.id,
            event_type=EventType.RUN_FAILED,
            summary="Bootstrap observable run failed.",
            payload={"reason": reason, "error": error_payload},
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
        goal = self.session.scalar(select(Goal).where(Goal.run_id == run_id).order_by(Goal.created_at.asc()))
        if not goal:
            raise RuntimeError(f"No global goal found for run {run_id}.")
        return goal

    def _require_context_pack(self, context_pack_id: str):
        from charlotte.persistence.models import ContextPack

        pack = self.session.get(ContextPack, context_pack_id)
        if not pack:
            raise RuntimeError(f"Context pack {context_pack_id} not found.")
        return pack
