ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'run_finalization_requested';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'run_finalization_started';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'run_finalization_completed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'run_finalization_failed';
ALTER TYPE "EventType" ADD VALUE IF NOT EXISTS 'run_finalization_skipped';

ALTER TYPE "ArtifactType" ADD VALUE IF NOT EXISTS 'final_report';

CREATE INDEX IF NOT EXISTS "ix_workflow_actions_run_type_status_created_at"
  ON "workflow_actions"("run_id", "action_type", "status", "created_at");

CREATE INDEX IF NOT EXISTS "ix_artifacts_run_key_status"
  ON "artifacts"("run_id", "artifact_key", "status");

CREATE INDEX IF NOT EXISTS "ix_events_run_type_created_at"
  ON "events"("run_id", "event_type", "created_at");
