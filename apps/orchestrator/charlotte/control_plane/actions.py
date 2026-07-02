from __future__ import annotations

from charlotte.persistence.models import WorkflowActionType


EXECUTABLE_ACTION_TYPES: set[WorkflowActionType] = {
    WorkflowActionType.WORK_SESSION,
    WorkflowActionType.ARTIFACT_GENERATION,
    WorkflowActionType.REVIEW_TASK,
    WorkflowActionType.CROSS_TEAM_DISCUSSION,
    WorkflowActionType.DECISION_ARBITRATION,
    WorkflowActionType.ARTIFACT_REVISION,
    WorkflowActionType.RUN_FINALIZATION,
}


def is_action_executable(action_type: WorkflowActionType) -> bool:
    return action_type in EXECUTABLE_ACTION_TYPES
