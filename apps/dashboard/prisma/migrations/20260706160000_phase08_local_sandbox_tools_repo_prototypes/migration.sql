ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'sandbox_session_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'sandbox_snapshot_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'sandbox_artifact_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'repo_exploration_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'repo_exploration_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'prototype_task_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'prototype_task_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'github_operation_completed';

ALTER TYPE "SandboxCommandStatus" ADD VALUE IF NOT EXISTS 'timed_out';
ALTER TYPE "SandboxCommandStatus" ADD VALUE IF NOT EXISTS 'denied';

ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'goal_needs_repo_context';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'goal_needs_pr_context';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'technical_unknown_requires_prototype';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'prototype_completed';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'prototype_failed';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'repo_exploration_completed';

ALTER TYPE "ToolCallStatus" ADD VALUE IF NOT EXISTS 'skipped';
ALTER TYPE "ToolCallStatus" ADD VALUE IF NOT EXISTS 'denied';

ALTER TABLE "sandbox_sessions"
  ADD COLUMN IF NOT EXISTS "workflow_action_id" UUID,
  ADD COLUMN IF NOT EXISTS "goal_id" UUID,
  ADD COLUMN IF NOT EXISTS "workspace_path" TEXT,
  ADD COLUMN IF NOT EXISTS "artifacts_path" TEXT,
  ADD COLUMN IF NOT EXISTS "snapshot_path" TEXT,
  ADD COLUMN IF NOT EXISTS "status_reason" TEXT;

ALTER TABLE "sandbox_commands"
  ADD COLUMN IF NOT EXISTS "tool_call_id" UUID,
  ADD COLUMN IF NOT EXISTS "cwd" TEXT,
  ADD COLUMN IF NOT EXISTS "timeout_ms" INTEGER,
  ADD COLUMN IF NOT EXISTS "env_summary" JSONB,
  ADD COLUMN IF NOT EXISTS "started_at" TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS "ended_at" TIMESTAMPTZ;

ALTER TABLE "capability_grants"
  ADD COLUMN IF NOT EXISTS "preset" TEXT,
  ADD COLUMN IF NOT EXISTS "policy_version" TEXT,
  ADD COLUMN IF NOT EXISTS "expires_at" TIMESTAMPTZ;

ALTER TABLE "tool_calls"
  ADD COLUMN IF NOT EXISTS "capability_grant_id" UUID,
  ADD COLUMN IF NOT EXISTS "sandbox_session_id" UUID,
  ADD COLUMN IF NOT EXISTS "parent_tool_call_id" UUID,
  ADD COLUMN IF NOT EXISTS "input_summary" TEXT,
  ADD COLUMN IF NOT EXISTS "error_summary" TEXT;

CREATE TABLE IF NOT EXISTS "repo_tasks" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "workflow_action_id" UUID,
  "agent_session_id" UUID,
  "target_type" TEXT NOT NULL,
  "target_ref" TEXT NOT NULL,
  "status" TEXT NOT NULL,
  "input_payload" JSONB NOT NULL DEFAULT '{}'::jsonb,
  "report_payload" JSONB,
  "files_inspected" JSONB NOT NULL DEFAULT '[]'::jsonb,
  "diff_summary" JSONB,
  "github_pr_url" TEXT,
  "started_at" TIMESTAMPTZ,
  "ended_at" TIMESTAMPTZ,
  "created_at" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT "repo_tasks_pkey" PRIMARY KEY ("id")
);

CREATE TABLE IF NOT EXISTS "sandbox_artifacts" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "sandbox_session_id" UUID NOT NULL,
  "sandbox_command_id" UUID,
  "artifact_type" TEXT NOT NULL,
  "relative_path" TEXT NOT NULL,
  "size_bytes" INTEGER NOT NULL,
  "content_hash" TEXT NOT NULL,
  "summary" TEXT NOT NULL,
  "created_at" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT "sandbox_artifacts_pkey" PRIMARY KEY ("id")
);

CREATE INDEX IF NOT EXISTS "ix_sandbox_sessions_run_id_status_started_at"
  ON "sandbox_sessions"("run_id", "status", "started_at");
CREATE INDEX IF NOT EXISTS "ix_sandbox_sessions_workflow_action_id"
  ON "sandbox_sessions"("workflow_action_id");
CREATE INDEX IF NOT EXISTS "ix_sandbox_sessions_goal_id"
  ON "sandbox_sessions"("goal_id");

CREATE INDEX IF NOT EXISTS "ix_sandbox_commands_sandbox_session_id_created_at"
  ON "sandbox_commands"("sandbox_session_id", "created_at");
CREATE INDEX IF NOT EXISTS "ix_sandbox_commands_tool_call_id"
  ON "sandbox_commands"("tool_call_id");

CREATE INDEX IF NOT EXISTS "ix_capability_grants_run_id_status_created_at"
  ON "capability_grants"("run_id", "status", "created_at");
CREATE INDEX IF NOT EXISTS "ix_capability_grants_workflow_action_id"
  ON "capability_grants"("workflow_action_id");

CREATE INDEX IF NOT EXISTS "ix_tool_calls_workflow_action_id"
  ON "tool_calls"("workflow_action_id");
CREATE INDEX IF NOT EXISTS "ix_tool_calls_capability_grant_id"
  ON "tool_calls"("capability_grant_id");
CREATE INDEX IF NOT EXISTS "ix_tool_calls_sandbox_session_id"
  ON "tool_calls"("sandbox_session_id");

CREATE INDEX IF NOT EXISTS "ix_repo_tasks_run_id_status_created_at"
  ON "repo_tasks"("run_id", "status", "created_at");
CREATE INDEX IF NOT EXISTS "ix_repo_tasks_workflow_action_id"
  ON "repo_tasks"("workflow_action_id");

CREATE INDEX IF NOT EXISTS "ix_sandbox_artifacts_run_id_created_at"
  ON "sandbox_artifacts"("run_id", "created_at");
CREATE INDEX IF NOT EXISTS "ix_sandbox_artifacts_sandbox_session_id"
  ON "sandbox_artifacts"("sandbox_session_id");

ALTER TABLE "sandbox_sessions"
  ADD CONSTRAINT "sandbox_sessions_workflow_action_id_fkey"
  FOREIGN KEY ("workflow_action_id") REFERENCES "workflow_actions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "sandbox_sessions"
  ADD CONSTRAINT "sandbox_sessions_goal_id_fkey"
  FOREIGN KEY ("goal_id") REFERENCES "goals"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "sandbox_commands"
  ADD CONSTRAINT "sandbox_commands_tool_call_id_fkey"
  FOREIGN KEY ("tool_call_id") REFERENCES "tool_calls"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "tool_calls"
  ADD CONSTRAINT "tool_calls_capability_grant_id_fkey"
  FOREIGN KEY ("capability_grant_id") REFERENCES "capability_grants"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "tool_calls"
  ADD CONSTRAINT "tool_calls_sandbox_session_id_fkey"
  FOREIGN KEY ("sandbox_session_id") REFERENCES "sandbox_sessions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "tool_calls"
  ADD CONSTRAINT "tool_calls_parent_tool_call_id_fkey"
  FOREIGN KEY ("parent_tool_call_id") REFERENCES "tool_calls"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "repo_tasks"
  ADD CONSTRAINT "repo_tasks_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "repo_tasks"
  ADD CONSTRAINT "repo_tasks_workflow_action_id_fkey"
  FOREIGN KEY ("workflow_action_id") REFERENCES "workflow_actions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "repo_tasks"
  ADD CONSTRAINT "repo_tasks_agent_session_id_fkey"
  FOREIGN KEY ("agent_session_id") REFERENCES "agent_sessions"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "sandbox_artifacts"
  ADD CONSTRAINT "sandbox_artifacts_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "sandbox_artifacts"
  ADD CONSTRAINT "sandbox_artifacts_sandbox_session_id_fkey"
  FOREIGN KEY ("sandbox_session_id") REFERENCES "sandbox_sessions"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "sandbox_artifacts"
  ADD CONSTRAINT "sandbox_artifacts_sandbox_command_id_fkey"
  FOREIGN KEY ("sandbox_command_id") REFERENCES "sandbox_commands"("id") ON DELETE SET NULL ON UPDATE CASCADE;
