from __future__ import annotations

from typing import NotRequired, TypedDict


class RunGraphState(TypedDict, total=False):
    run_id: str
    graph_mode: str
    resume_from_node: str
    graph_checkpoint_id: str
    goal_id: str
    child_goal_ids: list[str]
    initial_prompt: str
    context_pack_id: str
    agent_id: str
    agent_session_id: str
    model_call_id: str
    project_director_goal_titles: list[str]
    trigger_ids: list[str]
    workflow_action_ids: list[str]
    work_session_ids: list[str]
    decision_ids: list[str]
    role_snapshot_ids: list[str]
    sandbox_session_id: str
    sandbox_command_id: str
    knowledge_atom_id: str
    second_brain_update_id: str
    model_output: str
    control_loop_reason: str
    iteration_count: int
    checkpoint_resume_from_node: str
    checkpoint_resume_state: dict[str, object]
    events_written: list[str]
    errors: NotRequired[list[str]]
