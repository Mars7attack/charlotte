import Link from "next/link";
import {
  Agent,
  AgentSession,
  Artifact,
  ArtifactVersion,
  CapabilityGrant,
  ContextPack,
  Decision,
  Discussion,
  DiscussionRound,
  Event,
  Goal,
  KnowledgeAtom,
  MetricsSnapshot,
  ModelCall,
  RepoTask,
  RoleSnapshot,
  Run,
  SandboxCommand,
  SandboxArtifact,
  SandboxSession,
  SecondBrainLink,
  SecondBrainNote,
  SecondBrainUpdate,
  StateDigest,
  ToolCall,
  Trigger,
  WorkflowAction,
  WorkSession,
} from "@prisma/client";

import { ControlPlanePanels } from "@/components/control-plane/control-plane-panels";
import { JsonPanel } from "@/components/json-panel";
import { MetricCard } from "@/components/metric-card";
import { StatusPill } from "@/components/status-pill";
import { TimelineFeed } from "@/components/timeline/timeline-feed";
import { runApiUrl, runExportUrl } from "@/lib/export-urls";
import { formatCurrency, formatDateTime, formatInteger } from "@/lib/format";

type SandboxWithCommands = SandboxSession & {
  commands: SandboxCommand[];
  artifacts: SandboxArtifact[];
  toolCalls: ToolCall[];
};

type AgentSessionWithRelations = AgentSession & {
  agent: Agent | null;
  modelCalls: ModelCall[];
};

type ArtifactWithRelations = Artifact & {
  currentVersion: ArtifactVersion | null;
  versions: Array<
    ArtifactVersion & {
      reviewSessions: AgentSession[];
      revisedVersions: ArtifactVersion[];
    }
  >;
};

type DiscussionWithRelations = Discussion & {
  rounds: DiscussionRound[];
  decisions: Decision[];
};

type RunDetail = Run & {
  goals: Goal[];
  events: Event[];
  contextPacks: ContextPack[];
  modelCalls: ModelCall[];
  metricsSnapshots: MetricsSnapshot[];
  agentSessions: AgentSessionWithRelations[];
  sandboxSessions: SandboxWithCommands[];
  sandboxArtifacts: SandboxArtifact[];
  capabilityGrants: CapabilityGrant[];
  repoTasks: RepoTask[];
  knowledgeAtoms: KnowledgeAtom[];
  secondBrainUpdates: SecondBrainUpdate[];
  secondBrainNotes: SecondBrainNote[];
  secondBrainLinks: SecondBrainLink[];
  stateDigests: StateDigest[];
  triggers: Trigger[];
  workflowActions: WorkflowAction[];
  workSessions: WorkSession[];
  decisions: Decision[];
  artifacts: ArtifactWithRelations[];
  discussions: DiscussionWithRelations[];
  roleSnapshots: RoleSnapshot[];
  toolCalls: ToolCall[];
};

type RunDetailPageViewProps = {
  run: RunDetail;
};

function readModelCallCost(call: ModelCall): number {
  const params = call.params;
  if (params && typeof params === "object" && !Array.isArray(params)) {
    const value = (params as Record<string, unknown>).response_cost;
    if (typeof value === "string" || typeof value === "number") {
      const parsed = Number(value);
      if (Number.isFinite(parsed)) {
        return parsed;
      }
    }
  }

  return Number(call.costEstimate ?? 0);
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function readCurrentSnapshotMetrics(run: RunDetail): Record<string, unknown> {
  const current =
    run.metricsSnapshots.find((snapshot) => snapshot.scopeType === "run" && snapshot.isCurrent) ??
    run.metricsSnapshots.find((snapshot) => snapshot.scopeType === "run");
  const value = current?.metrics ?? current?.payload;
  return asRecord(value);
}

function readCurrentSnapshotTotals(run: RunDetail): Record<string, unknown> {
  return asRecord(readCurrentSnapshotMetrics(run).totals);
}

const CORE_FINALIZATION_ARTIFACT_KEYS = [
  "01_project_brief",
  "02_prd",
  "03_tech_spec",
  "04_marketing_plan",
  "05_backlog",
  "06_risk_review",
];

export function RunDetailPageView({ run }: RunDetailPageViewProps) {
  const globalGoal = run.goals.find((goal) => goal.parentGoalId === null) ?? run.goals[0];
  const snapshotMetrics = readCurrentSnapshotMetrics(run);
  const snapshotTotals = readCurrentSnapshotTotals(run);
  const totalInputTokens = run.modelCalls.reduce(
    (total, call) => total + (call.inputTokens ?? 0),
    0,
  );
  const totalOutputTokens = run.modelCalls.reduce(
    (total, call) => total + (call.outputTokens ?? 0),
    0,
  );
  const totalCostEstimate = run.modelCalls.reduce((total, call) => total + readModelCallCost(call), 0);
  const qualitySignal = typeof snapshotTotals.quality_signal === "string" ? snapshotTotals.quality_signal : "unknown";
  const latestSandbox = run.sandboxSessions.at(-1);
  const sandboxCommandCount = run.sandboxSessions.reduce((total, sandbox) => total + sandbox.commands.length, 0);
  const sandboxArtifactCount = run.sandboxSessions.reduce((total, sandbox) => total + sandbox.artifacts.length, 0);
  const latestUpdate = run.secondBrainUpdates.at(-1);
  const compressionActions = run.workflowActions.filter(
    (action) => action.actionType === "CONTEXT_COMPRESSION",
  );
  const latestCompression = compressionActions.at(-1);
  const reportCount = run.agentSessions.filter((session) => session.outputPayload).length + run.workSessions.filter((session) => session.rollupReport).length;
  const reviewSessions = run.agentSessions.filter((session) => {
    const contract = session.outputContract?.toLowerCase();
    return contract === "review_report" || Boolean(session.reviewKind) || Boolean(session.qualitySignal);
  });
  const arbitrationSessions = run.agentSessions.filter(
    (session) => session.outputContract?.toLowerCase() === "arbitration_result",
  );
  const revisedVersions = run.artifacts.flatMap((artifact) =>
    artifact.versions.filter(
      (version) => version.revisedFromVersionId || version.revisionReason || version.revisionRequest,
    ),
  );
  const marketingSessionsCount = run.workSessions.filter((workSession) => workSession.domain === "marketing").length;
  const v1ArtifactCount = run.artifacts.filter((artifact) => artifact.artifactFamily === "v1").length;
  const requiredGoals = run.goals.filter((goal) => goal.priority === "REQUIRED");
  const requiredGoalsValidated = requiredGoals.filter((goal) => goal.status === "VALIDATED").length;
  const coreArtifacts = run.artifacts.filter((artifact) =>
    CORE_FINALIZATION_ARTIFACT_KEYS.includes(artifact.artifactKey),
  );
  const missingCoreArtifactKeys = CORE_FINALIZATION_ARTIFACT_KEYS.filter(
    (artifactKey) =>
      !run.artifacts.some((artifact) => artifact.artifactKey === artifactKey && Boolean(artifact.currentVersionId)),
  );
  const finalReport = run.artifacts.find((artifact) => artifact.artifactKey === "07_final_report");
  const finalizationActions = run.workflowActions.filter((action) => action.actionType === "RUN_FINALIZATION");
  const latestFinalizationAction = finalizationActions.at(-1);
  const latestFinalizationOutput = asRecord(latestFinalizationAction?.outputPayload);
  const finalizationMetrics = asRecord(snapshotMetrics.finalization_metrics);
  const readinessStatus =
    String(latestFinalizationOutput.readiness_status ?? "") ||
    (run.status === "COMPLETED" && run.stopReason === "finalized"
      ? "finalized"
      : missingCoreArtifactKeys.length > 0 || requiredGoalsValidated < requiredGoals.length
        ? "not_ready"
        : finalReport?.currentVersionId
          ? "finalized"
          : "ready");
  const finalizationStatus =
    String(latestFinalizationOutput.status ?? finalizationMetrics.latest_status ?? "") ||
    (run.status === "COMPLETED" && run.stopReason === "finalized" ? "finalized" : "not_started");
  const pendingSecondBrainCandidates = run.knowledgeAtoms.filter((atom) => atom.status === "CANDIDATE").length;
  const finalizationBlockers = [
    ...(requiredGoalsValidated < requiredGoals.length ? ["required_goals_not_validated"] : []),
    ...missingCoreArtifactKeys.map((artifactKey) => `missing_${artifactKey}`),
    ...(run.metricsSnapshots.some((snapshot) => snapshot.scopeType === "run" && snapshot.isCurrent)
      ? []
      : ["current_metrics_snapshot_missing"]),
    ...(pendingSecondBrainCandidates > 0 ? ["second_brain_candidates_pending"] : []),
  ];

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-6 py-10 lg:px-10">
      <section className="rounded-[36px] border border-white/10 bg-[linear-gradient(160deg,_rgba(16,24,39,0.98),_rgba(11,16,28,0.98)),radial-gradient(circle_at_top_right,_rgba(56,189,248,0.24),_transparent_34%)] p-8 shadow-[0_36px_120px_-48px_rgba(2,8,20,0.95)]">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">
          <div className="space-y-4">
            <Link href="/runs" className="text-sm font-medium text-sky-200 hover:text-sky-100">
              ← Retour aux runs
            </Link>
            <div className="flex flex-wrap items-center gap-3">
              <StatusPill label={run.status} />
              <StatusPill label={globalGoal?.status ?? "not_started"} />
            </div>
            <h1 className="text-4xl font-semibold tracking-tight text-white">{run.title}</h1>
            <p className="max-w-3xl text-base leading-8 text-slate-300">{run.initialPrompt}</p>
            <dl className="grid gap-3 text-sm text-slate-300 sm:grid-cols-2">
              <div>
                <dt className="font-semibold text-white">Global goal</dt>
                <dd>{run.globalGoal}</dd>
              </div>
              <div>
                <dt className="font-semibold text-white">Stop reason</dt>
                <dd>{run.stopReason ?? "n/a"}</dd>
              </div>
              <div>
                <dt className="font-semibold text-white">Started</dt>
                <dd>{formatDateTime(run.startedAt)}</dd>
              </div>
              <div>
                <dt className="font-semibold text-white">Ended</dt>
                <dd>{formatDateTime(run.endedAt)}</dd>
              </div>
            </dl>
            <div className="flex flex-wrap gap-3">
              <Link
                href={`/runs/${run.id}/goals`}
                className="rounded-full border border-sky-300/30 px-4 py-2 text-sm font-medium text-sky-100"
              >
                Goals
              </Link>
              <Link
                href={`/runs/${run.id}/timeline`}
                className="rounded-full border border-orange-300/30 px-4 py-2 text-sm font-medium text-orange-100"
              >
                Timeline
              </Link>
              <Link
                href={`/runs/${run.id}/agents`}
                className="rounded-full border border-emerald-300/30 px-4 py-2 text-sm font-medium text-emerald-100"
              >
                Agents
              </Link>
              <Link
                href={`/runs/${run.id}/sessions`}
                className="rounded-full border border-teal-300/30 px-4 py-2 text-sm font-medium text-teal-100"
              >
                Sessions
              </Link>
              <Link
                href={`/runs/${run.id}/reports`}
                className="rounded-full border border-rose-300/30 px-4 py-2 text-sm font-medium text-rose-100"
              >
                Reports
              </Link>
              <Link
                href={`/runs/${run.id}/artifacts`}
                className="rounded-full border border-amber-300/30 px-4 py-2 text-sm font-medium text-amber-100"
              >
                Artifacts
              </Link>
              <Link
                href={`/runs/${run.id}/reviews`}
                className="rounded-full border border-cyan-300/30 px-4 py-2 text-sm font-medium text-cyan-100"
              >
                Reviews
              </Link>
              <Link
                href={`/runs/${run.id}/discussions`}
                className="rounded-full border border-lime-300/30 px-4 py-2 text-sm font-medium text-lime-100"
              >
                Discussions
              </Link>
              <Link
                href={`/runs/${run.id}/sandboxes`}
                className="rounded-full border border-violet-300/30 px-4 py-2 text-sm font-medium text-violet-100"
              >
                Sandboxes
              </Link>
              <Link
                href={`/runs/${run.id}/metrics`}
                className="rounded-full border border-fuchsia-300/30 px-4 py-2 text-sm font-medium text-fuchsia-100"
              >
                Metrics
              </Link>
            </div>
            <div className="flex flex-wrap gap-3 text-sm text-slate-300">
              <a href={runExportUrl(run.id, "metrics-report")} className="text-sky-200 hover:text-sky-100">
                metrics_report.json
              </a>
              <a href={runExportUrl(run.id, "timeline")} className="text-sky-200 hover:text-sky-100">
                timeline_export.json
              </a>
              <a href={runExportUrl(run.id, "decision-log")} className="text-sky-200 hover:text-sky-100">
                decision_log.json
              </a>
              <a href={runExportUrl(run.id, "second-brain-candidates")} className="text-sky-200 hover:text-sky-100">
                second_brain_candidates.json
              </a>
              <a href={runExportUrl(run.id, "artifact-bundle-manifest")} className="text-sky-200 hover:text-sky-100">
                artifact_bundle_manifest.json
              </a>
              <a href={runExportUrl(run.id, "artifact-bundle")} className="text-sky-200 hover:text-sky-100">
                artifact_bundle.json
              </a>
              <a href={runExportUrl(run.id, "metrics-csv")} className="text-sky-200 hover:text-sky-100">
                metrics.csv
              </a>
              <a href={runExportUrl(run.id, "run-json")} className="text-sky-200 hover:text-sky-100">
                run.json
              </a>
            </div>
          </div>

          <div className="grid min-w-full gap-4 sm:grid-cols-2 lg:min-w-[520px] lg:grid-cols-2">
            <MetricCard label="Goals" value={formatInteger(run.goals.length)} />
            <MetricCard label="Triggers" value={formatInteger(run.triggers.length)} />
            <MetricCard label="Actions" value={formatInteger(run.workflowActions.length)} />
            <MetricCard label="Decisions" value={formatInteger(run.decisions.length)} />
            <MetricCard
              label="Artifacts"
              value={formatInteger(run.artifacts.length)}
              hint={`${formatInteger(v1ArtifactCount)} V1 · ${formatInteger(run.artifacts.reduce((total, artifact) => total + artifact.versions.length, 0))} versions`}
            />
            <MetricCard
              label="Agent Sessions"
              value={formatInteger(run.agentSessions.length)}
              hint={`${formatInteger(run.agentSessions.filter((session) => session.validationStatus === "INVALID").length)} invalid`}
            />
            <MetricCard
              label="Reports"
              value={formatInteger(reportCount)}
              hint={`${formatInteger(run.workSessions.length)} work sessions`}
            />
            <MetricCard
              label="Reviews"
              value={formatInteger(reviewSessions.length)}
              hint={`${formatInteger(arbitrationSessions.length)} arbitrations`}
            />
            <MetricCard
              label="Marketing"
              value={formatInteger(marketingSessionsCount)}
              hint="work sessions"
            />
            <MetricCard
              label="Discussions"
              value={formatInteger(run.discussions.length)}
              hint={`${formatInteger(run.discussions.reduce((total, discussion) => total + discussion.rounds.length, 0))} rounds`}
            />
            <MetricCard
              label="Revisions"
              value={formatInteger(revisedVersions.length)}
              hint="artifact versions"
            />
            <MetricCard
              label="Tokens"
              value={formatInteger(totalInputTokens + totalOutputTokens)}
              hint={`${formatInteger(totalInputTokens)} in / ${formatInteger(totalOutputTokens)} out`}
            />
            <MetricCard
              label="Cost"
              value={formatCurrency(totalCostEstimate)}
              hint="successful model calls only"
            />
            <MetricCard
              label="Quality"
              value={qualitySignal}
              hint={`${formatInteger(run.metricsSnapshots.filter((snapshot) => snapshot.isCurrent).length)} current snapshot(s)`}
            />
            <MetricCard
              label="Second Brain"
              value={latestUpdate?.status ?? "n/a"}
              hint={`${formatInteger(run.knowledgeAtoms.length)} atom(s) · ${formatInteger(run.secondBrainNotes.length)} note(s)`}
            />
            <MetricCard
              label="Compression"
              value={latestCompression?.status ?? "n/a"}
              hint={`${formatInteger(compressionActions.length)} action(s)`}
            />
            <MetricCard
              label="Tools"
              value={formatInteger(run.toolCalls.length)}
              hint={`${formatInteger(run.capabilityGrants.length)} grant(s)`}
            />
            <MetricCard
              label="Sandboxes"
              value={formatInteger(run.sandboxSessions.length)}
              hint={`${formatInteger(sandboxCommandCount)} command(s) · ${formatInteger(sandboxArtifactCount)} artifact(s)`}
            />
            <MetricCard
              label="Repo Tasks"
              value={formatInteger(run.repoTasks.length)}
              hint="Phase 08"
            />
            <MetricCard
              label="Finalization"
              value={finalizationStatus}
              hint={`${formatInteger(finalizationActions.length)} action(s)`}
            />
            <MetricCard
              label="Final Report"
              value={finalReport?.currentVersionId ? "present" : "missing"}
              hint={finalReport?.currentVersion?.contentHash ?? "07_final_report.md"}
            />
          </div>
        </div>

        {run.finalSummary ? (
          <div className="mt-8 rounded-[28px] border border-white/10 bg-white/5 p-5">
            <p className="text-xs font-semibold uppercase tracking-[0.28em] text-orange-200">
              Final summary
            </p>
            <p className="mt-3 whitespace-pre-wrap text-sm leading-7 text-slate-200">
              {run.finalSummary}
            </p>
          </div>
        ) : null}
      </section>

      <section className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.24em] text-sky-200">
              Phase 10
            </p>
            <h2 className="mt-2 text-xl font-semibold text-white">Validation & Finalization</h2>
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <StatusPill label={readinessStatus} />
              <StatusPill label={finalizationStatus} />
              <span className="text-sm text-slate-300">
                {formatInteger(requiredGoalsValidated)}/{formatInteger(requiredGoals.length)} required goals validated
              </span>
              <span className="text-sm text-slate-300">
                {formatInteger(coreArtifacts.length)}/{formatInteger(CORE_FINALIZATION_ARTIFACT_KEYS.length)} core artifacts present
              </span>
            </div>
          </div>
          <div className="flex flex-wrap gap-3 text-sm">
            <a href={runApiUrl(run.id, "validation/readiness")} className="rounded-md border border-sky-300/30 px-3 py-2 text-sky-100">
              readiness.json
            </a>
            <a href={runApiUrl(run.id, "validation/checks")} className="rounded-md border border-cyan-300/30 px-3 py-2 text-cyan-100">
              checks.json
            </a>
            <a href={runApiUrl(run.id, "final-report")} className="rounded-md border border-emerald-300/30 px-3 py-2 text-emerald-100">
              final_report
            </a>
            <a href={runExportUrl(run.id, "artifact-bundle")} className="rounded-md border border-amber-300/30 px-3 py-2 text-amber-100">
              artifact_bundle.json
            </a>
          </div>
        </div>
        <div className="mt-5 grid gap-4 lg:grid-cols-3">
          <MetricCard label="Readiness" value={readinessStatus} hint={run.stopReason ?? "stop reason pending"} />
          <MetricCard label="Blockers" value={formatInteger(finalizationBlockers.length)} hint={finalizationBlockers.slice(0, 2).join(", ") || "none"} />
          <MetricCard label="Exports" value="available" hint="manifest, bundle, csv, run json" />
        </div>
        <div className="mt-5 grid gap-4 lg:grid-cols-2">
          <JsonPanel title="Latest finalization output" value={latestFinalizationOutput} />
          <JsonPanel
            title="Finalization blockers"
            value={{
              missing_core_artifacts: missingCoreArtifactKeys,
              required_goals_total: requiredGoals.length,
              required_goals_validated: requiredGoalsValidated,
              pending_second_brain_candidates: pendingSecondBrainCandidates,
            }}
          />
        </div>
      </section>

      <section className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
        <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
          <div className="mb-5">
            <h2 className="text-xl font-semibold text-white">Timeline</h2>
            <p className="mt-1 text-sm text-slate-300">
              Chaine causale complete entre events, triggers, actions et decisions.
            </p>
          </div>
          <TimelineFeed
            events={run.events}
            triggers={run.triggers}
            workflowActions={run.workflowActions}
            decisions={run.decisions}
            workSessions={run.workSessions}
            artifacts={run.artifacts}
            reviewSessions={reviewSessions}
          />
        </article>

        <div className="space-y-6">
          <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-xl font-semibold text-white">Phase 05 Quality Loop</h2>
                <p className="mt-1 text-sm text-slate-300">
                  Reviews, discussions, arbitrations and artifact revisions visible from this run.
                </p>
              </div>
              <div className="flex flex-wrap gap-3">
                <Link
                  href={`/runs/${run.id}/reviews`}
                  className="rounded-full border border-cyan-300/30 px-4 py-2 text-sm font-medium text-cyan-100"
                >
                  Reviews
                </Link>
                <Link
                  href={`/runs/${run.id}/discussions`}
                  className="rounded-full border border-lime-300/30 px-4 py-2 text-sm font-medium text-lime-100"
                >
                  Discussions
                </Link>
              </div>
            </div>
            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              <MetricCard label="Quality signals" value={formatInteger(reviewSessions.filter((session) => session.qualitySignal).length)} />
              <MetricCard label="Discussions" value={formatInteger(run.discussions.length)} />
              <MetricCard label="Arbitrations" value={formatInteger(arbitrationSessions.length)} />
              <MetricCard label="Artifact revisions" value={formatInteger(revisedVersions.length)} />
            </div>
          </article>

          <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
            <h2 className="text-xl font-semibold text-white">Model Calls</h2>
            <div className="mt-5 space-y-4">
              {run.modelCalls.map((call) => (
                <div key={call.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="flex flex-wrap items-center gap-3">
                    <StatusPill label={call.status} />
                    <span className="text-sm text-white">{call.provider}</span>
                    <span className="text-sm text-slate-300">{call.model}</span>
                  </div>
                  <dl className="mt-4 grid gap-2 text-sm text-slate-300">
                    <div>Latency: {call.latencyMs ?? "n/a"} ms</div>
                    <div>
                      Tokens: {call.inputTokens ?? "n/a"} in / {call.outputTokens ?? "n/a"} out
                    </div>
                    <div>Error visible: {call.status === "FAILED" ? "yes" : "no"}</div>
                  </dl>
                  {call.responseText ? (
                    <p className="mt-3 whitespace-pre-wrap text-sm leading-7 text-slate-100">
                      {call.responseText}
                    </p>
                  ) : null}
                  <div className="mt-4">
                    <JsonPanel title="Params" value={call.params} />
                  </div>
                </div>
              ))}
            </div>
          </article>

          <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
            <h2 className="text-xl font-semibold text-white">Context Packs</h2>
            <div className="mt-5 space-y-4">
              {run.contextPacks.map((pack) => (
                <div key={pack.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-center justify-between gap-3">
                    <StatusPill label={pack.contextType} />
                    <span className="text-sm text-slate-300">
                      {formatInteger(pack.tokenEstimate)} tokens est.
                    </span>
                  </div>
                  <p className="mt-3 text-sm text-slate-200">{pack.content}</p>
                  <div className="mt-4">
                    <JsonPanel title="Input sources" value={pack.inputSources} />
                  </div>
                </div>
              ))}
            </div>
          </article>

          <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <h2 className="text-xl font-semibold text-white">Sandbox Tools</h2>
              <Link
                href={`/runs/${run.id}/sandboxes`}
                className="rounded-full border border-violet-300/30 px-4 py-2 text-sm font-medium text-violet-100"
              >
                Open cockpit
              </Link>
            </div>
            {latestSandbox ? (
              <div className="mt-5 space-y-4">
                <div className="flex flex-wrap items-center gap-3">
                  <StatusPill label={latestSandbox.status} />
                  <span className="text-sm text-slate-300">{latestSandbox.provider}</span>
                  <span className="text-sm text-slate-300">
                    {formatInteger(latestSandbox.artifacts.length)} artifact(s)
                  </span>
                </div>
                {run.capabilityGrants.map((grant) => (
                  <div
                    key={grant.id}
                    className="rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-slate-200"
                  >
                    Capability grant: {JSON.stringify(grant.grantedCapabilities)}
                  </div>
                ))}
                {latestSandbox.commands.map((command) => (
                  <div
                    key={command.id}
                    className="rounded-2xl border border-white/10 bg-white/5 p-4"
                  >
                    <div className="flex flex-wrap items-center gap-3">
                      <StatusPill label={command.status} />
                      <span className="text-sm text-slate-300">{command.command}</span>
                    </div>
                    <p className="mt-3 text-sm text-slate-200">
                      Exit code: {command.exitCode ?? "n/a"} · Duration:{" "}
                      {command.durationMs ?? "n/a"} ms
                    </p>
                    <div className="mt-4 grid gap-4">
                      <JsonPanel title="stdout preview" value={command.stdoutPreview ?? ""} />
                      <JsonPanel title="stderr preview" value={command.stderrPreview ?? ""} />
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-4 text-sm text-slate-300">Aucune sandbox session encore tracee.</p>
            )}
          </article>

          <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
            <h2 className="text-xl font-semibold text-white">Second Brain Local</h2>
            <div className="mt-5 space-y-4">
              {run.knowledgeAtoms.map((atom) => (
                <div key={atom.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="flex flex-wrap items-center gap-3">
                    <StatusPill label={atom.atomType} />
                    <StatusPill label={atom.status} />
                  </div>
                  <p className="mt-3 font-medium text-white">{atom.title}</p>
                  <p className="mt-2 text-sm text-slate-200">{atom.summary}</p>
                  <div className="mt-4">
                    <JsonPanel title="Knowledge payload" value={atom.payload} />
                  </div>
                </div>
              ))}
              {run.secondBrainUpdates.map((update) => (
                <div
                  key={update.id}
                  className="rounded-2xl border border-white/10 bg-white/5 p-4"
                >
                  <div className="flex flex-wrap items-center gap-3">
                    <StatusPill label={update.status} />
                    <span className="text-sm text-slate-300">
                      {formatDateTime(update.createdAt)}
                    </span>
                  </div>
                  <div className="mt-4 grid gap-4">
                    <JsonPanel title="Created notes" value={update.createdNotes} />
                    <JsonPanel title="Updated notes" value={update.updatedNotes} />
                    <JsonPanel title="Warnings" value={update.warnings} />
                  </div>
                </div>
              ))}
            </div>
          </article>

          <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
            <h2 className="text-xl font-semibold text-white">Context Compression</h2>
            <div className="mt-5 space-y-4">
              {compressionActions.length > 0 ? (
                compressionActions.map((action) => (
                  <div key={action.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                    <div className="flex flex-wrap items-center gap-3">
                      <StatusPill label={action.status} />
                      <span className="text-sm text-slate-300">
                        {String((action.inputPayload as Record<string, unknown>)?.mode ?? "state_digest")}
                      </span>
                    </div>
                    <p className="mt-3 text-sm text-slate-200">{action.reason}</p>
                    <div className="mt-4 grid gap-4">
                      <JsonPanel title="Input payload" value={action.inputPayload} />
                      <JsonPanel title="Output payload" value={action.outputPayload} />
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-sm text-slate-300">Aucune compression de contexte visible pour ce run.</p>
              )}
            </div>
          </article>
        </div>
      </section>

      <ControlPlanePanels
        triggers={run.triggers}
        workflowActions={run.workflowActions}
        workSessions={run.workSessions}
        decisions={run.decisions}
        roleSnapshots={run.roleSnapshots}
        toolCalls={run.toolCalls}
      />
    </main>
  );
}
