ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'metrics_snapshot_requested';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'metrics_snapshot_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'metrics_snapshot_reused';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'metrics_snapshot_superseded';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'metrics_snapshot_failed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'run_export_created';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'run_comparison_created';

ALTER TABLE "metrics_snapshots"
  ADD COLUMN IF NOT EXISTS "scope_type" TEXT,
  ADD COLUMN IF NOT EXISTS "scope_id" TEXT,
  ADD COLUMN IF NOT EXISTS "metrics" JSONB,
  ADD COLUMN IF NOT EXISTS "dedupe_key" TEXT,
  ADD COLUMN IF NOT EXISTS "source_hash" TEXT,
  ADD COLUMN IF NOT EXISTS "generated_by" TEXT,
  ADD COLUMN IF NOT EXISTS "contract_version" TEXT,
  ADD COLUMN IF NOT EXISTS "supersedes_snapshot_id" UUID,
  ADD COLUMN IF NOT EXISTS "is_current" BOOLEAN;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM pg_constraint
    WHERE conname = 'metrics_snapshots_supersedes_snapshot_id_fkey'
  ) THEN
    ALTER TABLE "metrics_snapshots"
      ADD CONSTRAINT "metrics_snapshots_supersedes_snapshot_id_fkey"
      FOREIGN KEY ("supersedes_snapshot_id") REFERENCES "metrics_snapshots"("id")
      ON DELETE SET NULL
      DEFERRABLE INITIALLY IMMEDIATE;
  END IF;
END $$;

CREATE INDEX IF NOT EXISTS "ix_metrics_snapshots_run_scope"
  ON "metrics_snapshots"("run_id", "scope_type", "scope_id");

CREATE INDEX IF NOT EXISTS "ix_metrics_snapshots_run_scope_current"
  ON "metrics_snapshots"("run_id", "scope_type", "is_current");

CREATE INDEX IF NOT EXISTS "ix_metrics_snapshots_dedupe_key"
  ON "metrics_snapshots"("dedupe_key");

CREATE INDEX IF NOT EXISTS "ix_metrics_snapshots_source_hash"
  ON "metrics_snapshots"("source_hash");

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM pg_constraint
    WHERE conname = 'uq_metrics_snapshots_logical'
  ) THEN
    ALTER TABLE "metrics_snapshots"
      ADD CONSTRAINT "uq_metrics_snapshots_logical"
      UNIQUE ("run_id", "scope_type", "scope_id", "source_hash", "contract_version");
  END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS "uq_metrics_snapshots_current"
  ON "metrics_snapshots"("run_id", "scope_type", "scope_id", "contract_version")
  WHERE "is_current" IS TRUE
    AND "scope_type" IS NOT NULL
    AND "scope_id" IS NOT NULL
    AND "contract_version" IS NOT NULL;
