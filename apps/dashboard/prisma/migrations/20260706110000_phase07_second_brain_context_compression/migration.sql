ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'knowledge_atom_candidate_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'knowledge_atom_accepted';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'knowledge_atom_skipped';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_boot_context_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_search_executed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_update_requested';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_update_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_update_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_update_failed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_note_written';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_note_updated';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_link_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_moc_updated';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_reflect_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_reflect_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_reflect_skipped';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'second_brain_reflect_failed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'context_compression_requested';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'context_compression_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'context_compression_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'context_compression_skipped';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'context_compression_failed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'state_digest_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'state_digest_superseded';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'role_snapshot_superseded';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'work_session_summary_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'discussion_summary_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'artifact_summary_created';

ALTER TYPE "KnowledgeAtomStatus" ADD VALUE IF NOT EXISTS 'accepted';
ALTER TYPE "KnowledgeAtomStatus" ADD VALUE IF NOT EXISTS 'written';
ALTER TYPE "KnowledgeAtomStatus" ADD VALUE IF NOT EXISTS 'duplicate';
ALTER TYPE "KnowledgeAtomStatus" ADD VALUE IF NOT EXISTS 'skipped';
ALTER TYPE "KnowledgeAtomStatus" ADD VALUE IF NOT EXISTS 'superseded';
ALTER TYPE "KnowledgeAtomStatus" ADD VALUE IF NOT EXISTS 'failed';

ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'work_session_completed';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'decision_validated';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'decision_superseded';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'artifact_version_created';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'review_report_created';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'discussion_completed';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'arbitration_completed';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'final_report_readiness_created';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'second_brain_update_requested';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'context_compression_requested';
ALTER TYPE "TriggerType" ADD VALUE IF NOT EXISTS 'context_budget_pressure';

ALTER TABLE "knowledge_atoms"
  ADD COLUMN IF NOT EXISTS "atom_key" TEXT,
  ADD COLUMN IF NOT EXISTS "dedupe_key" TEXT,
  ADD COLUMN IF NOT EXISTS "source_hash" TEXT,
  ADD COLUMN IF NOT EXISTS "note_id" UUID,
  ADD COLUMN IF NOT EXISTS "confidence" NUMERIC(4, 3),
  ADD COLUMN IF NOT EXISTS "linked_goals" JSONB,
  ADD COLUMN IF NOT EXISTS "linked_artifacts" JSONB,
  ADD COLUMN IF NOT EXISTS "linked_decisions" JSONB,
  ADD COLUMN IF NOT EXISTS "source_refs" JSONB,
  ADD COLUMN IF NOT EXISTS "contract_version" TEXT NOT NULL DEFAULT 'phase07.v1';

CREATE INDEX IF NOT EXISTS "ix_knowledge_atoms_run_id_atom_type_status_created_at"
  ON "knowledge_atoms"("run_id", "atom_type", "status", "created_at");
CREATE INDEX IF NOT EXISTS "ix_knowledge_atoms_run_id_dedupe_key"
  ON "knowledge_atoms"("run_id", "dedupe_key");
CREATE INDEX IF NOT EXISTS "ix_knowledge_atoms_source_hash"
  ON "knowledge_atoms"("source_hash");

ALTER TABLE "second_brain_updates"
  ADD COLUMN IF NOT EXISTS "workflow_action_id" UUID,
  ADD COLUMN IF NOT EXISTS "trigger_id" UUID,
  ADD COLUMN IF NOT EXISTS "context_pack_id" UUID,
  ADD COLUMN IF NOT EXISTS "update_kind" TEXT NOT NULL DEFAULT 'update',
  ADD COLUMN IF NOT EXISTS "dedupe_key" TEXT,
  ADD COLUMN IF NOT EXISTS "source_hash" TEXT,
  ADD COLUMN IF NOT EXISTS "ras_result" JSONB,
  ADD COLUMN IF NOT EXISTS "dedupe_report" JSONB,
  ADD COLUMN IF NOT EXISTS "write_report" JSONB,
  ADD COLUMN IF NOT EXISTS "created_links" JSONB NOT NULL DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS "updated_mocs" JSONB NOT NULL DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS "started_at" TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS "ended_at" TIMESTAMPTZ;

CREATE UNIQUE INDEX IF NOT EXISTS "uq_second_brain_updates_logical"
  ON "second_brain_updates"("run_id", "update_kind", "dedupe_key");
CREATE INDEX IF NOT EXISTS "ix_second_brain_updates_workflow_action_id"
  ON "second_brain_updates"("workflow_action_id");
CREATE INDEX IF NOT EXISTS "ix_second_brain_updates_trigger_id"
  ON "second_brain_updates"("trigger_id");
CREATE INDEX IF NOT EXISTS "ix_second_brain_updates_context_pack_id"
  ON "second_brain_updates"("context_pack_id");
CREATE INDEX IF NOT EXISTS "ix_second_brain_updates_run_id_status_created_at"
  ON "second_brain_updates"("run_id", "status", "created_at");

CREATE TABLE IF NOT EXISTS "second_brain_notes" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "note_key" TEXT NOT NULL,
  "note_type" TEXT NOT NULL,
  "status" TEXT NOT NULL,
  "write_status" TEXT NOT NULL DEFAULT 'indexed',
  "title" TEXT NOT NULL,
  "file_path" TEXT NOT NULL,
  "frontmatter" JSONB NOT NULL DEFAULT '{}'::jsonb,
  "content_markdown" TEXT NOT NULL,
  "summary" TEXT NOT NULL,
  "tags" JSONB NOT NULL DEFAULT '[]'::jsonb,
  "source_atom_ids" JSONB NOT NULL DEFAULT '[]'::jsonb,
  "source_refs" JSONB NOT NULL DEFAULT '[]'::jsonb,
  "linked_moc_keys" JSONB NOT NULL DEFAULT '[]'::jsonb,
  "content_hash" TEXT NOT NULL,
  "last_indexed_at" TIMESTAMPTZ,
  "last_verified_at" TIMESTAMPTZ,
  "recovery_error" TEXT,
  "created_at" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  "updated_at" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT "second_brain_notes_pkey" PRIMARY KEY ("id")
);

CREATE TABLE IF NOT EXISTS "second_brain_links" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "source_note_id" UUID NOT NULL,
  "target_note_id" UUID,
  "target_note_key" TEXT NOT NULL,
  "link_type" TEXT NOT NULL,
  "source_refs" JSONB NOT NULL DEFAULT '[]'::jsonb,
  "created_at" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT "second_brain_links_pkey" PRIMARY KEY ("id")
);

CREATE TABLE IF NOT EXISTS "state_digests" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "workflow_action_id" UUID,
  "trigger_id" UUID,
  "goal_id" UUID,
  "digest_type" TEXT NOT NULL DEFAULT 'run_state',
  "summary" TEXT NOT NULL,
  "content" JSONB NOT NULL DEFAULT '{}'::jsonb,
  "source_refs" JSONB NOT NULL DEFAULT '[]'::jsonb,
  "source_hash" TEXT NOT NULL,
  "contract_version" TEXT NOT NULL DEFAULT 'phase07.v1',
  "is_current" BOOLEAN NOT NULL DEFAULT TRUE,
  "supersedes_digest_id" UUID,
  "superseded_at" TIMESTAMPTZ,
  "created_at" TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT "state_digests_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX IF NOT EXISTS "uq_second_brain_notes_note_key"
  ON "second_brain_notes"("note_key");
CREATE INDEX IF NOT EXISTS "ix_second_brain_notes_run_id_type_status_created_at"
  ON "second_brain_notes"("run_id", "note_type", "status", "created_at");
CREATE INDEX IF NOT EXISTS "ix_second_brain_notes_content_hash"
  ON "second_brain_notes"("content_hash");

CREATE UNIQUE INDEX IF NOT EXISTS "uq_second_brain_links_logical"
  ON "second_brain_links"("source_note_id", "target_note_key", "link_type");
CREATE INDEX IF NOT EXISTS "ix_second_brain_links_run_id_link_type_created_at"
  ON "second_brain_links"("run_id", "link_type", "created_at");

CREATE INDEX IF NOT EXISTS "ix_state_digests_run_id_digest_type_created_at"
  ON "state_digests"("run_id", "digest_type", "created_at");
CREATE INDEX IF NOT EXISTS "ix_state_digests_run_id_is_current_created_at"
  ON "state_digests"("run_id", "is_current", "created_at");

ALTER TABLE "second_brain_notes"
  ADD CONSTRAINT "second_brain_notes_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "second_brain_links"
  ADD CONSTRAINT "second_brain_links_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "second_brain_links"
  ADD CONSTRAINT "second_brain_links_source_note_id_fkey"
  FOREIGN KEY ("source_note_id") REFERENCES "second_brain_notes"("id") ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE "second_brain_links"
  ADD CONSTRAINT "second_brain_links_target_note_id_fkey"
  FOREIGN KEY ("target_note_id") REFERENCES "second_brain_notes"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "state_digests"
  ADD CONSTRAINT "state_digests_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "role_snapshots"
  ADD COLUMN IF NOT EXISTS "source_refs" JSONB NOT NULL DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS "source_hash" TEXT,
  ADD COLUMN IF NOT EXISTS "contract_version" TEXT NOT NULL DEFAULT 'phase07.v1',
  ADD COLUMN IF NOT EXISTS "is_current" BOOLEAN NOT NULL DEFAULT TRUE,
  ADD COLUMN IF NOT EXISTS "superseded_at" TIMESTAMPTZ;

WITH ranked_role_snapshots AS (
  SELECT
    "id",
    ROW_NUMBER() OVER (PARTITION BY "run_id", "role" ORDER BY "created_at" DESC, "id" DESC) AS rank_value
  FROM "role_snapshots"
)
UPDATE "role_snapshots"
SET
  "is_current" = ranked_role_snapshots.rank_value = 1,
  "superseded_at" = CASE WHEN ranked_role_snapshots.rank_value = 1 THEN NULL ELSE COALESCE("role_snapshots"."superseded_at", "role_snapshots"."created_at") END
FROM ranked_role_snapshots
WHERE ranked_role_snapshots."id" = "role_snapshots"."id";
