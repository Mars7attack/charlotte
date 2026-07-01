CREATE TYPE "GraphCheckpointStatus" AS ENUM ('entered', 'completed', 'failed');

CREATE TABLE "graph_checkpoints" (
  "id" UUID NOT NULL,
  "run_id" UUID NOT NULL,
  "graph_name" TEXT NOT NULL,
  "node_name" TEXT NOT NULL,
  "resume_node_name" TEXT NOT NULL,
  "sequence_number" INTEGER NOT NULL,
  "checkpoint_status" "GraphCheckpointStatus" NOT NULL,
  "state_payload" JSONB NOT NULL,
  "error_payload" JSONB,
  "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "consumed_at" TIMESTAMP(3),

  CONSTRAINT "graph_checkpoints_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX "graph_checkpoints_run_id_graph_name_sequence_number_key"
  ON "graph_checkpoints"("run_id", "graph_name", "sequence_number");
CREATE INDEX "graph_checkpoints_run_id_graph_name_created_at_idx"
  ON "graph_checkpoints"("run_id", "graph_name", "created_at");
CREATE INDEX "graph_checkpoints_run_id_graph_name_checkpoint_status_created_at_idx"
  ON "graph_checkpoints"("run_id", "graph_name", "checkpoint_status", "created_at");

ALTER TABLE "graph_checkpoints"
  ADD CONSTRAINT "graph_checkpoints_run_id_fkey"
  FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
