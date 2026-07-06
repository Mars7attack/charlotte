ALTER TYPE "ArtifactType" ADD VALUE IF NOT EXISTS 'prd';
ALTER TYPE "ArtifactType" ADD VALUE IF NOT EXISTS 'tech_spec';
ALTER TYPE "ArtifactType" ADD VALUE IF NOT EXISTS 'marketing_plan';
ALTER TYPE "ArtifactType" ADD VALUE IF NOT EXISTS 'backlog';
ALTER TYPE "ArtifactType" ADD VALUE IF NOT EXISTS 'risk_review';
ALTER TYPE "ArtifactType" ADD VALUE IF NOT EXISTS 'final_report_readiness';

ALTER TYPE "ArtifactStatus" ADD VALUE IF NOT EXISTS 'ready_for_finalization';
ALTER TYPE "ArtifactStatus" ADD VALUE IF NOT EXISTS 'blocked';

ALTER TYPE "RoleSnapshotRole" ADD VALUE IF NOT EXISTS 'marketing_supervisor';

ALTER TABLE "agent_sessions" ADD COLUMN IF NOT EXISTS "artifact_key" TEXT;
ALTER TABLE "agent_sessions" ADD COLUMN IF NOT EXISTS "source_refs" JSONB;

ALTER TABLE "work_sessions" ADD COLUMN IF NOT EXISTS "source_refs" JSONB;
ALTER TABLE "work_sessions" ADD COLUMN IF NOT EXISTS "dedupe_key" TEXT;

ALTER TABLE "decisions" ADD COLUMN IF NOT EXISTS "impacted_artifacts" JSONB;
ALTER TABLE "decisions" ADD COLUMN IF NOT EXISTS "impacted_goals" JSONB;

ALTER TABLE "artifacts" ADD COLUMN IF NOT EXISTS "canonical_key" TEXT;
ALTER TABLE "artifacts" ADD COLUMN IF NOT EXISTS "artifact_family" TEXT;

ALTER TABLE "artifact_versions" ADD COLUMN IF NOT EXISTS "readiness_payload" JSONB;
ALTER TABLE "artifact_versions" ADD COLUMN IF NOT EXISTS "gap_payload" JSONB;

UPDATE "artifacts"
SET "canonical_key" = CASE "artifact_key"
  WHEN '01_project_brief' THEN 'project_brief'
  WHEN '02_product_scope_mvp' THEN 'product_scope_mvp'
  WHEN '03_technical_architecture_brief' THEN 'technical_architecture_brief'
  WHEN '04_test_strategy_draft' THEN 'test_strategy_draft'
  WHEN '05_decision_log' THEN 'decision_log'
  ELSE "canonical_key"
END
WHERE "canonical_key" IS NULL;

UPDATE "artifacts"
SET "artifact_family" = 'phase04'
WHERE "artifact_family" IS NULL
  AND "artifact_key" IN (
    '01_project_brief',
    '02_product_scope_mvp',
    '03_technical_architecture_brief',
    '04_test_strategy_draft',
    '05_decision_log'
  );

CREATE INDEX IF NOT EXISTS "ix_agent_sessions_run_id_artifact_key"
  ON "agent_sessions"("run_id", "artifact_key");

CREATE INDEX IF NOT EXISTS "ix_work_sessions_workflow_action_id_session_type_dedupe_key"
  ON "work_sessions"("workflow_action_id", "session_type", "dedupe_key");

CREATE INDEX IF NOT EXISTS "ix_artifacts_run_id_canonical_key"
  ON "artifacts"("run_id", "canonical_key");

CREATE INDEX IF NOT EXISTS "ix_artifacts_run_id_artifact_family"
  ON "artifacts"("run_id", "artifact_family");
