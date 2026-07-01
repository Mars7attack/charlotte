CREATE TYPE "ValidationStatus" AS ENUM ('valid', 'invalid');

ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'agent_registry_loaded';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'agent_session_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'agent_session_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'agent_session_failed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'agent_output_validated';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'agent_output_validation_failed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'domain_work_session_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'domain_work_session_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'subagent_report_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'supervisor_rollup_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'review_report_created';

ALTER TYPE "ContextPackType" ADD VALUE IF NOT EXISTS 'continuation';
ALTER TYPE "ContextPackType" ADD VALUE IF NOT EXISTS 'supervisor_review';

ALTER TYPE "RoleSnapshotRole" ADD VALUE IF NOT EXISTS 'product_supervisor';
ALTER TYPE "RoleSnapshotRole" ADD VALUE IF NOT EXISTS 'cto_supervisor';
ALTER TYPE "RoleSnapshotRole" ADD VALUE IF NOT EXISTS 'review_supervisor';

ALTER TABLE "agent_sessions"
  ADD COLUMN "work_session_id" UUID,
  ADD COLUMN "context_pack_id" UUID,
  ADD COLUMN "output_contract" TEXT,
  ADD COLUMN "output_payload" JSONB,
  ADD COLUMN "validation_status" "ValidationStatus",
  ADD COLUMN "validation_errors" JSONB,
  ADD COLUMN "repair_attempts" INTEGER NOT NULL DEFAULT 0;

ALTER TABLE "agent_sessions"
  ADD CONSTRAINT "agent_sessions_work_session_id_fkey"
  FOREIGN KEY ("work_session_id") REFERENCES "work_sessions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "agent_sessions"
  ADD CONSTRAINT "agent_sessions_context_pack_id_fkey"
  FOREIGN KEY ("context_pack_id") REFERENCES "context_packs"("id") ON DELETE SET NULL ON UPDATE CASCADE;

CREATE INDEX "agent_sessions_run_id_agent_id_created_at_idx"
  ON "agent_sessions"("run_id", "agent_id", "created_at");
CREATE INDEX "agent_sessions_work_session_id_idx" ON "agent_sessions"("work_session_id");
CREATE INDEX "agent_sessions_output_contract_idx" ON "agent_sessions"("output_contract");
CREATE INDEX "agent_sessions_validation_status_idx" ON "agent_sessions"("validation_status");

ALTER TABLE "work_sessions"
  ADD COLUMN "session_type" TEXT,
  ADD COLUMN "domain" TEXT,
  ADD COLUMN "input_context_pack_id" UUID;

ALTER TABLE "work_sessions"
  ADD CONSTRAINT "work_sessions_input_context_pack_id_fkey"
  FOREIGN KEY ("input_context_pack_id") REFERENCES "context_packs"("id") ON DELETE SET NULL ON UPDATE CASCADE;

CREATE UNIQUE INDEX "work_sessions_workflow_action_id_session_type_key"
  ON "work_sessions"("workflow_action_id", "session_type");
CREATE INDEX "work_sessions_run_id_domain_session_type_idx"
  ON "work_sessions"("run_id", "domain", "session_type");

ALTER TABLE "decisions"
  ADD COLUMN "source_agent_session_id" UUID,
  ADD COLUMN "source_work_session_id" UUID;

ALTER TABLE "decisions"
  ADD CONSTRAINT "decisions_source_agent_session_id_fkey"
  FOREIGN KEY ("source_agent_session_id") REFERENCES "agent_sessions"("id") ON DELETE SET NULL ON UPDATE CASCADE;
ALTER TABLE "decisions"
  ADD CONSTRAINT "decisions_source_work_session_id_fkey"
  FOREIGN KEY ("source_work_session_id") REFERENCES "work_sessions"("id") ON DELETE SET NULL ON UPDATE CASCADE;

CREATE INDEX "decisions_source_agent_session_id_idx" ON "decisions"("source_agent_session_id");
CREATE INDEX "decisions_source_work_session_id_idx" ON "decisions"("source_work_session_id");
