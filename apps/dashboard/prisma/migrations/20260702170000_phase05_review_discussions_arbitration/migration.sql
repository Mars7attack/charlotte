ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'review_requested';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'review_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'review_skipped';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'quality_signal_recorded';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'contradiction_detected';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'discussion_requested';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'discussion_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'discussion_round_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'discussion_round_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'discussion_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'decision_arbitration_requested';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'decision_arbitration_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'decision_arbitration_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'decision_validated';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'decision_rejected';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'decision_superseded';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_revision_requested';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_revision_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_revision_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_revision_skipped';

ALTER TYPE "ContextPackType" ADD VALUE IF NOT EXISTS 'discussion';
ALTER TYPE "ContextPackType" ADD VALUE IF NOT EXISTS 'arbitration';
ALTER TYPE "ContextPackType" ADD VALUE IF NOT EXISTS 'artifact_revision';

ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'contradiction_detected';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'quality_score_below_threshold';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'decision_needs_arbitration';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'artifact_needs_revision';

ALTER TYPE "WorkflowActionType" ADD VALUE IF NOT EXISTS 'artifact_revision';

ALTER TABLE "agent_sessions" ADD COLUMN IF NOT EXISTS "workflow_action_id" UUID;
ALTER TABLE "agent_sessions" ADD COLUMN IF NOT EXISTS "review_kind" TEXT;
ALTER TABLE "agent_sessions" ADD COLUMN IF NOT EXISTS "quality_signal" TEXT;
ALTER TABLE "agent_sessions" ADD COLUMN IF NOT EXISTS "reviewed_artifact_id" UUID;
ALTER TABLE "agent_sessions" ADD COLUMN IF NOT EXISTS "reviewed_artifact_version_id" UUID;
ALTER TABLE "agent_sessions" ADD COLUMN IF NOT EXISTS "source_hash" TEXT;
ALTER TABLE "agent_sessions" ADD COLUMN IF NOT EXISTS "dedupe_key" TEXT;

ALTER TABLE "decisions" ADD COLUMN IF NOT EXISTS "source_arbitration_agent_session_id" UUID;
ALTER TABLE "decisions" ADD COLUMN IF NOT EXISTS "source_discussion_id" UUID;
ALTER TABLE "decisions" ADD COLUMN IF NOT EXISTS "arbitration_payload" JSONB;

ALTER TABLE "artifact_versions" ADD COLUMN IF NOT EXISTS "revised_from_version_id" UUID;
ALTER TABLE "artifact_versions" ADD COLUMN IF NOT EXISTS "revision_request" JSONB;
ALTER TABLE "artifact_versions" ADD COLUMN IF NOT EXISTS "revision_reason" TEXT;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'fk_agent_sessions_workflow_action_id'
  ) THEN
    ALTER TABLE "agent_sessions"
      ADD CONSTRAINT "fk_agent_sessions_workflow_action_id"
      FOREIGN KEY ("workflow_action_id") REFERENCES "workflow_actions"("id")
      ON DELETE SET NULL ON UPDATE CASCADE;
  END IF;
END $$;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'fk_agent_sessions_reviewed_artifact_id'
  ) THEN
    ALTER TABLE "agent_sessions"
      ADD CONSTRAINT "fk_agent_sessions_reviewed_artifact_id"
      FOREIGN KEY ("reviewed_artifact_id") REFERENCES "artifacts"("id")
      ON DELETE SET NULL ON UPDATE CASCADE;
  END IF;
END $$;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'fk_agent_sessions_reviewed_artifact_version_id'
  ) THEN
    ALTER TABLE "agent_sessions"
      ADD CONSTRAINT "fk_agent_sessions_reviewed_artifact_version_id"
      FOREIGN KEY ("reviewed_artifact_version_id") REFERENCES "artifact_versions"("id")
      ON DELETE SET NULL ON UPDATE CASCADE;
  END IF;
END $$;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'fk_decisions_source_arbitration_agent_session_id'
  ) THEN
    ALTER TABLE "decisions"
      ADD CONSTRAINT "fk_decisions_source_arbitration_agent_session_id"
      FOREIGN KEY ("source_arbitration_agent_session_id") REFERENCES "agent_sessions"("id")
      ON DELETE SET NULL ON UPDATE CASCADE;
  END IF;
END $$;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'fk_artifact_versions_revised_from_version_id'
  ) THEN
    ALTER TABLE "artifact_versions"
      ADD CONSTRAINT "fk_artifact_versions_revised_from_version_id"
      FOREIGN KEY ("revised_from_version_id") REFERENCES "artifact_versions"("id")
      ON DELETE SET NULL ON UPDATE CASCADE;
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS "discussions" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "goal_id" UUID,
  "trigger_id" UUID,
  "workflow_action_id" UUID,
  "title" TEXT NOT NULL,
  "objective" TEXT NOT NULL,
  "status" TEXT NOT NULL,
  "participants" JSONB NOT NULL,
  "budget_tokens" INTEGER,
  "max_rounds" INTEGER NOT NULL DEFAULT 4,
  "rounds_completed" INTEGER NOT NULL DEFAULT 0,
  "summary" JSONB,
  "decision_output" JSONB,
  "source_refs" JSONB NOT NULL,
  "dedupe_key" TEXT,
  "started_at" TIMESTAMPTZ,
  "ended_at" TIMESTAMPTZ,
  "created_at" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT "discussions_pkey" PRIMARY KEY ("id"),
  CONSTRAINT "discussions_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT "discussions_goal_id_fkey" FOREIGN KEY ("goal_id") REFERENCES "goals"("id") ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT "discussions_trigger_id_fkey" FOREIGN KEY ("trigger_id") REFERENCES "triggers"("id") ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT "discussions_workflow_action_id_fkey" FOREIGN KEY ("workflow_action_id") REFERENCES "workflow_actions"("id") ON DELETE SET NULL ON UPDATE CASCADE
);

CREATE TABLE IF NOT EXISTS "discussion_rounds" (
  "id" UUID NOT NULL,
  "discussion_id" UUID NOT NULL,
  "round_number" INTEGER NOT NULL,
  "round_type" TEXT NOT NULL,
  "status" TEXT NOT NULL,
  "facilitator_role" TEXT,
  "payload" JSONB NOT NULL,
  "messages" JSONB NOT NULL,
  "summary" TEXT,
  "source_agent_session_ids" JSONB NOT NULL,
  "source_model_call_ids" JSONB NOT NULL,
  "source_refs" JSONB NOT NULL,
  "started_at" TIMESTAMPTZ,
  "completed_at" TIMESTAMPTZ,
  "created_at" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT "discussion_rounds_pkey" PRIMARY KEY ("id"),
  CONSTRAINT "uq_discussion_rounds_number" UNIQUE ("discussion_id", "round_number"),
  CONSTRAINT "discussion_rounds_discussion_id_fkey" FOREIGN KEY ("discussion_id") REFERENCES "discussions"("id") ON DELETE CASCADE ON UPDATE CASCADE
);

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'fk_decisions_source_discussion_id'
  ) THEN
    ALTER TABLE "decisions"
      ADD CONSTRAINT "fk_decisions_source_discussion_id"
      FOREIGN KEY ("source_discussion_id") REFERENCES "discussions"("id")
      ON DELETE SET NULL ON UPDATE CASCADE;
  END IF;
END $$;

CREATE INDEX IF NOT EXISTS "ix_agent_sessions_workflow_action_id" ON "agent_sessions"("workflow_action_id");
CREATE INDEX IF NOT EXISTS "ix_agent_sessions_review_kind_quality_signal" ON "agent_sessions"("review_kind", "quality_signal");
CREATE INDEX IF NOT EXISTS "ix_agent_sessions_dedupe_key" ON "agent_sessions"("dedupe_key");

CREATE INDEX IF NOT EXISTS "ix_decisions_source_arbitration_agent_session_id" ON "decisions"("source_arbitration_agent_session_id");
CREATE INDEX IF NOT EXISTS "ix_decisions_source_discussion_id" ON "decisions"("source_discussion_id");

CREATE INDEX IF NOT EXISTS "ix_discussions_run_id_status_created_at" ON "discussions"("run_id", "status", "created_at");
CREATE INDEX IF NOT EXISTS "ix_discussions_goal_id_created_at" ON "discussions"("goal_id", "created_at");
CREATE INDEX IF NOT EXISTS "ix_discussions_workflow_action_id" ON "discussions"("workflow_action_id");
CREATE INDEX IF NOT EXISTS "ix_discussions_dedupe_key" ON "discussions"("dedupe_key");
CREATE INDEX IF NOT EXISTS "ix_discussion_rounds_discussion_id_created_at" ON "discussion_rounds"("discussion_id", "created_at");
