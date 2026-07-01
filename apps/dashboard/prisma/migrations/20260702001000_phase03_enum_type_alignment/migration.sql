ALTER TABLE "runs"
  ALTER COLUMN "status" TYPE "RunStatus"
  USING ("status"::text::"RunStatus");

ALTER TABLE "agent_sessions"
  ALTER COLUMN "status" TYPE "AgentSessionStatus"
  USING ("status"::text::"AgentSessionStatus");

ALTER TABLE "goals"
  ALTER COLUMN "status" TYPE "GoalStatus"
  USING ("status"::text::"GoalStatus"),
  ALTER COLUMN "priority" TYPE "GoalPriority"
  USING ("priority"::text::"GoalPriority");

ALTER TABLE "goal_status_history"
  ALTER COLUMN "previous_status" TYPE "GoalStatus"
  USING ("previous_status"::text::"GoalStatus"),
  ALTER COLUMN "new_status" TYPE "GoalStatus"
  USING ("new_status"::text::"GoalStatus");

ALTER TABLE "events"
  ALTER COLUMN "event_type" TYPE "EventType"
  USING ("event_type"::text::"EventType");

ALTER TABLE "context_packs"
  ALTER COLUMN "context_type" TYPE "ContextPackType"
  USING ("context_type"::text::"ContextPackType");

ALTER TABLE "model_calls"
  ALTER COLUMN "status" TYPE "ModelCallStatus"
  USING ("status"::text::"ModelCallStatus");

ALTER TABLE "sandbox_sessions"
  ALTER COLUMN "status" TYPE "SandboxSessionStatus"
  USING ("status"::text::"SandboxSessionStatus");

ALTER TABLE "sandbox_commands"
  ALTER COLUMN "status" TYPE "SandboxCommandStatus"
  USING ("status"::text::"SandboxCommandStatus");

ALTER TABLE "capability_grants"
  ALTER COLUMN "status" TYPE "CapabilityGrantStatus"
  USING ("status"::text::"CapabilityGrantStatus");

ALTER TABLE "knowledge_atoms"
  ALTER COLUMN "atom_type" TYPE "KnowledgeAtomType"
  USING ("atom_type"::text::"KnowledgeAtomType"),
  ALTER COLUMN "status" TYPE "KnowledgeAtomStatus"
  USING ("status"::text::"KnowledgeAtomStatus");

ALTER TABLE "second_brain_updates"
  ALTER COLUMN "status" TYPE "SecondBrainUpdateStatus"
  USING ("status"::text::"SecondBrainUpdateStatus");

ALTER TABLE "triggers"
  ALTER COLUMN "trigger_type" TYPE "TriggerType"
  USING ("trigger_type"::text::"TriggerType"),
  ALTER COLUMN "status" TYPE "TriggerStatus"
  USING ("status"::text::"TriggerStatus");

ALTER TABLE "workflow_actions"
  ALTER COLUMN "action_type" TYPE "WorkflowActionType"
  USING ("action_type"::text::"WorkflowActionType"),
  ALTER COLUMN "status" TYPE "WorkflowActionStatus"
  USING ("status"::text::"WorkflowActionStatus");

ALTER TABLE "work_sessions"
  ALTER COLUMN "status" TYPE "WorkSessionStatus"
  USING ("status"::text::"WorkSessionStatus");

ALTER TABLE "decisions"
  ALTER COLUMN "status" TYPE "DecisionStatus"
  USING ("status"::text::"DecisionStatus"),
  ALTER COLUMN "decision_type" TYPE "DecisionType"
  USING ("decision_type"::text::"DecisionType");

ALTER TABLE "role_snapshots"
  ALTER COLUMN "role" TYPE "RoleSnapshotRole"
  USING ("role"::text::"RoleSnapshotRole");

ALTER TABLE "tool_calls"
  ALTER COLUMN "status" TYPE "ToolCallStatus"
  USING ("status"::text::"ToolCallStatus");

ALTER TABLE "graph_checkpoints"
  ALTER COLUMN "checkpoint_status" TYPE "GraphCheckpointStatus"
  USING ("checkpoint_status"::text::"GraphCheckpointStatus");
