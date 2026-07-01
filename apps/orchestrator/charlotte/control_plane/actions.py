from __future__ import annotations

from charlotte.persistence.models import WorkflowActionType


EXECUTABLE_ACTION_TYPES: set[WorkflowActionType] = {
    WorkflowActionType.WORK_SESSION,
    WorkflowActionType.REVIEW_TASK,
    WorkflowActionType.DECISION_ARBITRATION,
    WorkflowActionType.RUN_FINALIZATION,
}


def is_action_executable(action_type: WorkflowActionType) -> bool:
    return action_type in EXECUTABLE_ACTION_TYPES
