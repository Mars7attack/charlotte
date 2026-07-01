from __future__ import annotations

from typing import NotRequired, TypedDict


class RunGraphState(TypedDict, total=False):
    run_id: str
    goal_id: str
    initial_prompt: str
    context_pack_id: str
    agent_id: str
    agent_session_id: str
    model_call_id: str
    sandbox_session_id: str
    sandbox_command_id: str
    knowledge_atom_id: str
    second_brain_update_id: str
    model_output: str
    events_written: list[str]
    errors: NotRequired[list[str]]
