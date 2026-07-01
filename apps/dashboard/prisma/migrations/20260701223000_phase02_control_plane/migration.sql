ALTER TYPE "GoalStatus" ADD VALUE IF NOT EXISTS 'needs_input';
ALTER TYPE "GoalStatus" ADD VALUE IF NOT EXISTS 'needs_review';
ALTER TYPE "GoalStatus" ADD VALUE IF NOT EXISTS 'needs_arbitration';
ALTER TYPE "GoalStatus" ADD VALUE IF NOT EXISTS 'rejected';
ALTER TYPE "GoalStatus" ADD VALUE IF NOT EXISTS 'superseded';
ALTER TYPE "GoalStatus" ADD VALUE IF NOT EXISTS 'cancelled';

CREATE TYPE "GoalPriority_new" AS ENUM ('required', 'recommended', 'optional', 'experimental');

ALTER TABLE "goals"
  ALTER COLUMN "priority" TYPE "GoalPriority_new"
  USING (
    CASE
      WHEN "priority"::text IN ('critical', 'high') THEN 'required'
      WHEN "priority"::text = 'medium' THEN 'recommended'
      WHEN "priority"::text = 'low' THEN 'optional'
      ELSE 'experimental'
    END
  )::"GoalPriority_new";

ALTER TYPE "GoalPriority" RENAME TO "GoalPriority_old";
ALTER TYPE "GoalPriority_new" RENAME TO "GoalPriority";
DROP TYPE "GoalPriority_old";

ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'goal_child_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'goal_blocker_added';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'trigger_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'trigger_resolved';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'workflow_action_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'workflow_action_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'workflow_action_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'workflow_action_failed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'workflow_action_skipped';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'work_session_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'work_session_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'decision_proposed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'role_snapshot_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'tool_called';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'control_loop_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'control_loop_paused';

CREATE TYPE "TriggerType" AS ENUM (
  'goal_blocked',
  'goal_ready_for_review',
  'goal_needs_arbitration',
  'decision_proposed',
  'all_required_goals_validated'
);

CREATE TYPE "TriggerStatus" AS ENUM ('open', 'resolved', 'ignored', 'failed');

CREATE TYPE "WorkflowActionType" AS ENUM (
  'work_session',
  'review_task',
  'decision_arbitration',
  'run_finalization',
  'subagent_task',
  'cross_team_discussion',
  'research_task',
  'repo_exploration',
  'prototype_task',
  'context_compression',
  'second_brain_update'
);

CREATE TYPE "WorkflowActionStatus" AS ENUM (
  'pending',
  'running',
  'completed',
  'failed',
  'cancelled',
  'skipped'
);

CREATE TYPE "WorkSessionStatus" AS ENUM ('created', 'running', 'completed', 'failed', 'cancelled');

CREATE TYPE "DecisionStatus" AS ENUM ('proposed', 'validated', 'rejected', 'superseded', 'deprecated');

CREATE TYPE "DecisionType" AS ENUM (
  'product',
  'technical',
  'marketing',
  'architecture',
  'workflow',
  'sandbox',
  'context',
  'second_brain'
);

CREATE TYPE "RoleSnapshotRole" AS ENUM ('project_director', 'control_plane');

CREATE TYPE "ToolCallStatus" AS ENUM ('running', 'completed', 'failed');

CREATE TABLE "triggers" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "source_event_id" UUID,
  "trigger_type" "TriggerType" NOT NULL,
  "source_type" TEXT NOT NULL,
  "source_id" TEXT NOT NULL,
  "dedupe_key" TEXT NOT NULL,
  "status" "TriggerStatus" NOT NULL,
  "reason" TEXT NOT NULL,
  "payload" JSONB NOT NULL,
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "resolved_at" TIMESTAMP(3),

  CONSTRAINT "triggers_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "workflow_actions" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "trigger_id" UUID,
  "dedupe_key" TEXT NOT NULL,
  "action_type" "WorkflowActionType" NOT NULL,
  "requested_by" TEXT NOT NULL,
  "assigned_to" TEXT,
  "status" "WorkflowActionStatus" NOT NULL,
  "reason" TEXT NOT NULL,
  "input_payload" JSONB NOT NULL,
  "output_payload" JSONB,
  "started_at" TIMESTAMP(3),
  "ended_at" TIMESTAMP(3),
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

  CONSTRAINT "workflow_actions_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "work_sessions" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "workflow_action_id" UUID,
  "owner_agent_id" UUID NOT NULL,
  "goal_id" UUID NOT NULL,
  "title" TEXT NOT NULL,
  "status" "WorkSessionStatus" NOT NULL,
  "summary" TEXT NOT NULL,
  "started_at" TIMESTAMP(3),
  "ended_at" TIMESTAMP(3),
  "rollup_report" JSONB NOT NULL,
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

  CONSTRAINT "work_sessions_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "decisions" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "workflow_action_id" UUID,
  "goal_id" UUID,
  "title" TEXT NOT NULL,
  "description" TEXT NOT NULL,
  "status" "DecisionStatus" NOT NULL,
  "decision_type" "DecisionType" NOT NULL,
  "owner_agent_id" UUID NOT NULL,
  "rationale" TEXT NOT NULL,
  "alternatives_considered" JSONB NOT NULL,
  "payload" JSONB NOT NULL,
  "supersedes_decision_id" UUID,
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "validated_at" TIMESTAMP(3),

  CONSTRAINT "decisions_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "role_snapshots" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "role" "RoleSnapshotRole" NOT NULL,
  "content" JSONB NOT NULL,
  "token_estimate" INTEGER NOT NULL,
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "supersedes_snapshot_id" UUID,

  CONSTRAINT "role_snapshots_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "tool_calls" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "workflow_action_id" UUID,
  "agent_session_id" UUID,
  "tool_name" TEXT NOT NULL,
  "input_payload" JSONB NOT NULL,
  "output_summary" TEXT NOT NULL,
  "output_payload" JSONB,
  "status" "ToolCallStatus" NOT NULL,
  "started_at" TIMESTAMP(3),
  "ended_at" TIMESTAMP(3),
  "duration_ms" INTEGER,
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

  CONSTRAINT "tool_calls_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX "triggers_run_id_trigger_type_source_type_source_id_dedupe_key_key"
  ON "triggers"("run_id", "trigger_type", "source_type", "source_id", "dedupe_key");
CREATE INDEX "triggers_run_id_status_created_at_idx" ON "triggers"("run_id", "status", "created_at");

CREATE UNIQUE INDEX "workflow_actions_trigger_id_action_type_dedupe_key_key"
  ON "workflow_actions"("trigger_id", "action_type", "dedupe_key");
CREATE INDEX "workflow_actions_run_id_status_created_at_idx"
  ON "workflow_actions"("run_id", "status", "created_at");

CREATE INDEX "work_sessions_run_id_status_created_at_idx"
  ON "work_sessions"("run_id", "status", "created_at");
CREATE INDEX "decisions_run_id_status_created_at_idx"
  ON "decisions"("run_id", "status", "created_at");
CREATE INDEX "role_snapshots_run_id_role_created_at_idx"
  ON "role_snapshots"("run_id", "role", "created_at");
CREATE INDEX "tool_calls_run_id_status_created_at_idx"
  ON "tool_calls"("run_id", "status", "created_at");

CREATE INDEX "goals_run_id_status_created_at_idx" ON "goals"("run_id", "status", "created_at");
CREATE INDEX "goals_parent_goal_id_idx" ON "goals"("parent_goal_id");
CREATE INDEX "goal_status_history_goal_id_created_at_idx"
  ON "goal_status_history"("goal_id", "created_at");
CREATE INDEX "events_run_id_created_at_idx" ON "events"("run_id", "created_at");
CREATE INDEX "context_packs_run_id_created_at_idx" ON "context_packs"("run_id", "created_at");
CREATE INDEX "model_calls_run_id_created_at_idx" ON "model_calls"("run_id", "created_at");
CREATE INDEX "metrics_snapshots_run_id_created_at_idx" ON "metrics_snapshots"("run_id", "created_at");

ALTER TABLE "triggers"
  ADD CONSTRAINT "triggers_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "triggers"
  ADD CONSTRAINT "triggers_source_event_id_fkey"
  FOREIGN KEY ("source_event_id") REFERENCES "events"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "workflow_actions"
  ADD CONSTRAINT "workflow_actions_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "workflow_actions"
  ADD CONSTRAINT "workflow_actions_trigger_id_fkey"
  FOREIGN KEY ("trigger_id") REFERENCES "triggers"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "work_sessions"
  ADD CONSTRAINT "work_sessions_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "work_sessions"
  ADD CONSTRAINT "work_sessions_workflow_action_id_fkey"
  FOREIGN KEY ("workflow_action_id") REFERENCES "workflow_actions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "work_sessions"
  ADD CONSTRAINT "work_sessions_owner_agent_id_fkey"
  FOREIGN KEY ("owner_agent_id") REFERENCES "agents"("id") ON DELETE RESTRICT ON UPDATE CASCADE;
ALTER TABLE "work_sessions"
  ADD CONSTRAINT "work_sessions_goal_id_fkey"
  FOREIGN KEY ("goal_id") REFERENCES "goals"("id") ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "decisions"
  ADD CONSTRAINT "decisions_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "decisions"
  ADD CONSTRAINT "decisions_workflow_action_id_fkey"
  FOREIGN KEY ("workflow_action_id") REFERENCES "workflow_actions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "decisions"
  ADD CONSTRAINT "decisions_goal_id_fkey"
  FOREIGN KEY ("goal_id") REFERENCES "goals"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "decisions"
  ADD CONSTRAINT "decisions_owner_agent_id_fkey"
  FOREIGN KEY ("owner_agent_id") REFERENCES "agents"("id") ON DELETE RESTRICT ON UPDATE CASCADE;
ALTER TABLE "decisions"
  ADD CONSTRAINT "decisions_supersedes_decision_id_fkey"
  FOREIGN KEY ("supersedes_decision_id") REFERENCES "decisions"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "role_snapshots"
  ADD CONSTRAINT "role_snapshots_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "role_snapshots"
  ADD CONSTRAINT "role_snapshots_supersedes_snapshot_id_fkey"
  FOREIGN KEY ("supersedes_snapshot_id") REFERENCES "role_snapshots"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "tool_calls"
  ADD CONSTRAINT "tool_calls_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "tool_calls"
  ADD CONSTRAINT "tool_calls_workflow_action_id_fkey"
  FOREIGN KEY ("workflow_action_id") REFERENCES "workflow_actions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "tool_calls"
  ADD CONSTRAINT "tool_calls_agent_session_id_fkey"
  FOREIGN KEY ("agent_session_id") REFERENCES "agent_sessions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
