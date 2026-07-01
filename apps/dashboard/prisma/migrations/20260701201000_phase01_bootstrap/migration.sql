-- CreateEnum
CREATE TYPE "RunStatus" AS ENUM ('created', 'running', 'completed', 'failed');

-- CreateEnum
CREATE TYPE "AgentSessionStatus" AS ENUM ('pending', 'running', 'completed', 'failed');

-- CreateEnum
CREATE TYPE "GoalStatus" AS ENUM ('not_started', 'in_progress', 'blocked', 'validated');

-- CreateEnum
CREATE TYPE "GoalPriority" AS ENUM ('low', 'medium', 'high', 'critical');

-- CreateEnum
CREATE TYPE "EventType" AS ENUM ('run_created', 'goal_created', 'run_started', 'goal_status_changed', 'context_pack_created', 'model_routed', 'agent_started', 'model_call_started', 'model_call_completed', 'model_call_failed', 'agent_completed', 'sandbox_session_started', 'capability_grant_created', 'sandbox_command_executed', 'knowledge_atom_created', 'second_brain_update_created', 'second_brain_update_skipped', 'metrics_snapshot_created', 'run_completed', 'run_failed');

-- CreateEnum
CREATE TYPE "ContextPackType" AS ENUM ('task', 'memory');

-- CreateEnum
CREATE TYPE "ModelCallStatus" AS ENUM ('pending', 'completed', 'failed');

-- CreateEnum
CREATE TYPE "SandboxSessionStatus" AS ENUM ('created', 'running', 'completed', 'failed');

-- CreateEnum
CREATE TYPE "SandboxCommandStatus" AS ENUM ('completed', 'failed');

-- CreateEnum
CREATE TYPE "CapabilityGrantStatus" AS ENUM ('granted', 'denied');

-- CreateEnum
CREATE TYPE "KnowledgeAtomType" AS ENUM ('DEC', 'INV', 'BRN', 'GOT', 'PAT', 'RUN', 'AGT');

-- CreateEnum
CREATE TYPE "KnowledgeAtomStatus" AS ENUM ('candidate', 'curated', 'rejected');

-- CreateEnum
CREATE TYPE "SecondBrainUpdateStatus" AS ENUM ('created', 'skipped', 'failed');

-- CreateTable
CREATE TABLE "runs" (
    "id" UUID NOT NULL,
    "title" TEXT NOT NULL,
    "initial_prompt" TEXT NOT NULL,
    "mode" TEXT NOT NULL,
    "status" "RunStatus" NOT NULL,
    "global_goal" TEXT NOT NULL,
    "config" JSONB NOT NULL,
    "started_at" TIMESTAMP(3),
    "ended_at" TIMESTAMP(3),
    "budget_tokens" INTEGER,
    "budget_cost" DECIMAL(10,4),
    "budget_time_seconds" INTEGER,
    "final_summary" TEXT,
    "stop_reason" TEXT,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "runs_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "agents" (
    "id" UUID NOT NULL,
    "slug" TEXT NOT NULL,
    "label" TEXT NOT NULL,
    "role" TEXT NOT NULL,
    "is_active" BOOLEAN NOT NULL DEFAULT true,
    "config" JSONB NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "agents_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "agent_sessions" (
    "id" UUID NOT NULL,
    "run_id" UUID NOT NULL,
    "agent_id" UUID NOT NULL,
    "status" "AgentSessionStatus" NOT NULL,
    "started_at" TIMESTAMP(3),
    "completed_at" TIMESTAMP(3),
    "summary" TEXT,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "agent_sessions_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "goals" (
    "id" UUID NOT NULL,
    "run_id" UUID NOT NULL,
    "parent_goal_id" UUID,
    "title" TEXT NOT NULL,
    "description" TEXT NOT NULL,
    "status" "GoalStatus" NOT NULL,
    "priority" "GoalPriority" NOT NULL,
    "owner_agent_id" UUID,
    "participants" JSONB NOT NULL,
    "validation_criteria" JSONB NOT NULL,
    "blockers" JSONB NOT NULL,
    "created_by" TEXT NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,
    "validated_at" TIMESTAMP(3),

    CONSTRAINT "goals_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "goal_status_history" (
    "id" UUID NOT NULL,
    "goal_id" UUID NOT NULL,
    "previous_status" "GoalStatus",
    "new_status" "GoalStatus" NOT NULL,
    "reason" TEXT NOT NULL,
    "changed_by" TEXT NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "goal_status_history_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "events" (
    "id" UUID NOT NULL,
    "run_id" UUID NOT NULL,
    "source_type" TEXT NOT NULL,
    "source_id" TEXT,
    "event_type" "EventType" NOT NULL,
    "summary" TEXT NOT NULL,
    "payload" JSONB NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "events_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "context_packs" (
    "id" UUID NOT NULL,
    "run_id" UUID NOT NULL,
    "agent_id" UUID,
    "goal_id" UUID NOT NULL,
    "context_type" "ContextPackType" NOT NULL,
    "input_sources" JSONB NOT NULL,
    "content" TEXT NOT NULL,
    "token_estimate" INTEGER NOT NULL,
    "created_by" TEXT NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "context_packs_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "model_calls" (
    "id" UUID NOT NULL,
    "run_id" UUID NOT NULL,
    "agent_session_id" UUID NOT NULL,
    "provider" TEXT NOT NULL,
    "model" TEXT NOT NULL,
    "input_tokens" INTEGER,
    "output_tokens" INTEGER,
    "cost_estimate" DECIMAL(10,4),
    "latency_ms" INTEGER,
    "params" JSONB NOT NULL,
    "status" "ModelCallStatus" NOT NULL,
    "response_text" TEXT,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "model_calls_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "metrics_snapshots" (
    "id" UUID NOT NULL,
    "run_id" UUID NOT NULL,
    "tokens_in" INTEGER NOT NULL DEFAULT 0,
    "tokens_out" INTEGER NOT NULL DEFAULT 0,
    "cost_estimate" DECIMAL(10,4),
    "latency_ms" INTEGER,
    "payload" JSONB NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "metrics_snapshots_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "sandbox_sessions" (
    "id" UUID NOT NULL,
    "run_id" UUID NOT NULL,
    "agent_session_id" UUID,
    "provider" TEXT NOT NULL,
    "status" "SandboxSessionStatus" NOT NULL,
    "capabilities" JSONB NOT NULL,
    "config" JSONB NOT NULL,
    "started_at" TIMESTAMP(3),
    "ended_at" TIMESTAMP(3),

    CONSTRAINT "sandbox_sessions_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "sandbox_commands" (
    "id" UUID NOT NULL,
    "sandbox_session_id" UUID NOT NULL,
    "command" TEXT NOT NULL,
    "status" "SandboxCommandStatus" NOT NULL,
    "exit_code" INTEGER,
    "stdout_preview" TEXT,
    "stderr_preview" TEXT,
    "files_changed" JSONB NOT NULL,
    "artifacts_created" JSONB NOT NULL,
    "duration_ms" INTEGER,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "sandbox_commands_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "capability_grants" (
    "id" UUID NOT NULL,
    "run_id" UUID NOT NULL,
    "agent_session_id" UUID,
    "workflow_action_id" UUID,
    "requested_capabilities" JSONB NOT NULL,
    "granted_capabilities" JSONB NOT NULL,
    "denied_capabilities" JSONB NOT NULL,
    "reason" TEXT NOT NULL,
    "status" "CapabilityGrantStatus" NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "capability_grants_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "knowledge_atoms" (
    "id" UUID NOT NULL,
    "run_id" UUID NOT NULL,
    "source_type" TEXT NOT NULL,
    "source_id" TEXT NOT NULL,
    "atom_type" "KnowledgeAtomType" NOT NULL,
    "title" TEXT NOT NULL,
    "summary" TEXT NOT NULL,
    "status" "KnowledgeAtomStatus" NOT NULL,
    "tags" JSONB NOT NULL,
    "payload" JSONB NOT NULL,
    "created_by_agent_id" UUID,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "knowledge_atoms_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "second_brain_updates" (
    "id" UUID NOT NULL,
    "run_id" UUID NOT NULL,
    "status" "SecondBrainUpdateStatus" NOT NULL,
    "input_atoms" JSONB NOT NULL,
    "created_notes" JSONB NOT NULL,
    "updated_notes" JSONB NOT NULL,
    "skipped_duplicates" JSONB NOT NULL,
    "warnings" JSONB NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "second_brain_updates_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "agents_slug_key" ON "agents"("slug");

-- AddForeignKey
ALTER TABLE "agent_sessions" ADD CONSTRAINT "agent_sessions_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "agent_sessions" ADD CONSTRAINT "agent_sessions_agent_id_fkey" FOREIGN KEY ("agent_id") REFERENCES "agents"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "goals" ADD CONSTRAINT "goals_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "goals" ADD CONSTRAINT "goals_parent_goal_id_fkey" FOREIGN KEY ("parent_goal_id") REFERENCES "goals"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "goals" ADD CONSTRAINT "goals_owner_agent_id_fkey" FOREIGN KEY ("owner_agent_id") REFERENCES "agents"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "goal_status_history" ADD CONSTRAINT "goal_status_history_goal_id_fkey" FOREIGN KEY ("goal_id") REFERENCES "goals"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "events" ADD CONSTRAINT "events_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "context_packs" ADD CONSTRAINT "context_packs_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "context_packs" ADD CONSTRAINT "context_packs_agent_id_fkey" FOREIGN KEY ("agent_id") REFERENCES "agents"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "context_packs" ADD CONSTRAINT "context_packs_goal_id_fkey" FOREIGN KEY ("goal_id") REFERENCES "goals"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "model_calls" ADD CONSTRAINT "model_calls_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "model_calls" ADD CONSTRAINT "model_calls_agent_session_id_fkey" FOREIGN KEY ("agent_session_id") REFERENCES "agent_sessions"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "metrics_snapshots" ADD CONSTRAINT "metrics_snapshots_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "sandbox_sessions" ADD CONSTRAINT "sandbox_sessions_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "sandbox_sessions" ADD CONSTRAINT "sandbox_sessions_agent_session_id_fkey" FOREIGN KEY ("agent_session_id") REFERENCES "agent_sessions"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "sandbox_commands" ADD CONSTRAINT "sandbox_commands_sandbox_session_id_fkey" FOREIGN KEY ("sandbox_session_id") REFERENCES "sandbox_sessions"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "capability_grants" ADD CONSTRAINT "capability_grants_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "capability_grants" ADD CONSTRAINT "capability_grants_agent_session_id_fkey" FOREIGN KEY ("agent_session_id") REFERENCES "agent_sessions"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "knowledge_atoms" ADD CONSTRAINT "knowledge_atoms_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "knowledge_atoms" ADD CONSTRAINT "knowledge_atoms_created_by_agent_id_fkey" FOREIGN KEY ("created_by_agent_id") REFERENCES "agents"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "second_brain_updates" ADD CONSTRAINT "second_brain_updates_run_id_fkey" FOREIGN KEY ("run_id") REFERENCES "runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

