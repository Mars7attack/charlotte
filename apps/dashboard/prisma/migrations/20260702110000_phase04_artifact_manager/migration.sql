ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_generation_requested';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_generation_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_version_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_generation_skipped';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_generation_failed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_validated';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_validation_failed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_review_requested';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_review_completed';

ALTER TYPE "ContextPackType" ADD VALUE IF NOT EXISTS 'artifact_generation';
ALTER TYPE "ContextPackType" ADD VALUE IF NOT EXISTS 'artifact_review';

ALTER TYPE "WorkflowActionType" ADD VALUE IF NOT EXISTS 'artifact_generation';

DO $$
BEGIN
  CREATE TYPE "ArtifactType" AS ENUM (
    'project_brief',
    'product_scope_mvp',
    'technical_architecture_brief',
    'test_strategy_draft',
    'decision_log'
  );
EXCEPTION
  WHEN duplicate_object THEN NULL;
END $$;

DO $$
BEGIN
  CREATE TYPE "ArtifactStatus" AS ENUM (
    'draft',
    'needs_review',
    'reviewed',
    'needs_revision',
    'superseded',
    'failed'
  );
EXCEPTION
  WHEN duplicate_object THEN NULL;
END $$;

DO $$
BEGIN
  CREATE TYPE "ArtifactContentFormat" AS ENUM (
    'markdown',
    'json'
  );
EXCEPTION
  WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE "artifacts" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "goal_id" UUID,
  "workflow_action_id" UUID,
  "name" TEXT NOT NULL,
  "artifact_key" TEXT NOT NULL,
  "artifact_type" "ArtifactType" NOT NULL,
  "status" "ArtifactStatus" NOT NULL,
  "owner_agent_id" UUID,
  "current_version_id" UUID,
  "metadata" JSONB NOT NULL DEFAULT '{}'::jsonb,
  "created_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "artifacts_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "artifact_versions" (
  "id" UUID NOT NULL,
  "artifact_id" UUID NOT NULL,
  "version_number" INTEGER NOT NULL,
  "title" TEXT NOT NULL,
  "content" TEXT NOT NULL,
  "content_format" "ArtifactContentFormat" NOT NULL,
  "content_hash" TEXT NOT NULL,
  "dedupe_key" TEXT NOT NULL,
  "source_hash" TEXT NOT NULL,
  "contract_version" TEXT NOT NULL,
  "summary" TEXT NOT NULL,
  "source_refs" JSONB NOT NULL DEFAULT '[]'::jsonb,
  "structured_payload" JSONB,
  "validation_payload" JSONB,
  "validation_status" "ValidationStatus",
  "validation_errors" JSONB,
  "created_by_agent_id" UUID,
  "source_workflow_action_id" UUID,
  "source_work_session_id" UUID,
  "source_agent_session_id" UUID,
  "source_context_pack_id" UUID,
  "source_model_call_id" UUID,
  "created_at" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "artifact_versions_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX "artifacts_run_id_artifact_key_key"
  ON "artifacts"("run_id", "artifact_key");
CREATE INDEX "artifacts_run_id_artifact_type_status_created_at_idx"
  ON "artifacts"("run_id", "artifact_type", "status", "created_at");
CREATE INDEX "artifacts_run_id_goal_id_idx"
  ON "artifacts"("run_id", "goal_id");
CREATE INDEX "artifacts_current_version_id_idx"
  ON "artifacts"("current_version_id");

CREATE UNIQUE INDEX "artifact_versions_artifact_id_version_number_key"
  ON "artifact_versions"("artifact_id", "version_number");
CREATE UNIQUE INDEX "artifact_versions_artifact_id_dedupe_key_key"
  ON "artifact_versions"("artifact_id", "dedupe_key");
CREATE INDEX "artifact_versions_artifact_id_content_hash_idx"
  ON "artifact_versions"("artifact_id", "content_hash");
CREATE INDEX "artifact_versions_artifact_id_source_hash_contract_version_idx"
  ON "artifact_versions"("artifact_id", "source_hash", "contract_version");
CREATE INDEX "artifact_versions_created_at_idx"
  ON "artifact_versions"("created_at");

ALTER TABLE "artifacts"
  ADD CONSTRAINT "artifacts_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "artifacts"
  ADD CONSTRAINT "artifacts_goal_id_fkey"
  FOREIGN KEY ("goal_id") REFERENCES "goals"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "artifacts"
  ADD CONSTRAINT "artifacts_workflow_action_id_fkey"
  FOREIGN KEY ("workflow_action_id") REFERENCES "workflow_actions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "artifacts"
  ADD CONSTRAINT "artifacts_owner_agent_id_fkey"
  FOREIGN KEY ("owner_agent_id") REFERENCES "agents"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "artifact_versions"
  ADD CONSTRAINT "artifact_versions_artifact_id_fkey"
  FOREIGN KEY ("artifact_id") REFERENCES "artifacts"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "artifact_versions"
  ADD CONSTRAINT "artifact_versions_created_by_agent_id_fkey"
  FOREIGN KEY ("created_by_agent_id") REFERENCES "agents"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "artifact_versions"
  ADD CONSTRAINT "artifact_versions_source_workflow_action_id_fkey"
  FOREIGN KEY ("source_workflow_action_id") REFERENCES "workflow_actions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "artifact_versions"
  ADD CONSTRAINT "artifact_versions_source_work_session_id_fkey"
  FOREIGN KEY ("source_work_session_id") REFERENCES "work_sessions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "artifact_versions"
  ADD CONSTRAINT "artifact_versions_source_agent_session_id_fkey"
  FOREIGN KEY ("source_agent_session_id") REFERENCES "agent_sessions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "artifact_versions"
  ADD CONSTRAINT "artifact_versions_source_context_pack_id_fkey"
  FOREIGN KEY ("source_context_pack_id") REFERENCES "context_packs"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "artifact_versions"
  ADD CONSTRAINT "artifact_versions_source_model_call_id_fkey"
  FOREIGN KEY ("source_model_call_id") REFERENCES "model_calls"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "artifacts"
  ADD CONSTRAINT "artifacts_current_version_id_fkey"
  FOREIGN KEY ("current_version_id") REFERENCES "artifact_versions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
