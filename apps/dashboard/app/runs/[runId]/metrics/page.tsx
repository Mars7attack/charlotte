import Link from "next/link";
import { notFound } from "next/navigation";

import { JsonPanel } from "@/components/json-panel";
import { MetricCard } from "@/components/metric-card";
import { StatusPill } from "@/components/status-pill";
import { runExportUrl } from "@/lib/export-urls";
import { formatCurrency, formatDateTime, formatInteger } from "@/lib/format";
import { getRunMetrics } from "@/lib/queries";

export const dynamic = "force-dynamic";

type MetricsPageProps = {
  params: Promise<{
    runId: string;
  }>;
};

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function section(metrics: unknown, key: string): Record<string, unknown> {
  return asRecord(asRecord(metrics)[key]);
}

function readNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

export default async function MetricsPage({ params }: MetricsPageProps) {
  const { runId } = await params;
  const data = await getRunMetrics(runId);

  if (!data.run) {
    notFound();
  }

  const metrics = asRecord(data.metrics);
  const totals = section(metrics, "totals");
  const modelMetrics = section(metrics, "model_metrics");
  const toolMetrics = section(metrics, "tool_metrics");
  const sandboxMetrics = section(metrics, "sandbox_metrics");
  const goalMetrics = section(metrics, "goal_metrics");
  const decisionMetrics = section(metrics, "decision_metrics");
  const contradictionMetrics = section(metrics, "contradiction_metrics");
  const secondBrainMetrics = section(metrics, "second_brain_metrics");
  const contextMetrics = section(metrics, "context_metrics");
  const finalizationMetrics = section(metrics, "finalization_metrics");
  const qualitySignal = section(metrics, "quality_signal");

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-6 px-6 py-8 lg:px-10">
      <section className="rounded-lg border border-white/10 bg-[#0d1522]/95 p-5 shadow-[0_24px_80px_-44px_rgba(2,8,20,0.95)]">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <Link href={`/runs/${runId}`} className="text-sm font-medium text-sky-200 hover:text-sky-100">
              Retour au run
            </Link>
            <p className="mt-4 text-xs uppercase tracking-[0.24em] text-fuchsia-200">Metrics</p>
            <h1 className="mt-2 text-2xl font-semibold text-white">{data.run.title}</h1>
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <StatusPill label={String(qualitySignal.signal ?? totals.quality_signal ?? "unknown")} />
              <span className="text-sm text-slate-300">
                Snapshot courant: {data.currentSnapshot ? data.currentSnapshot.id : "absent"}
              </span>
            </div>
          </div>
          <div className="flex flex-wrap gap-3 text-sm">
            <a href={runExportUrl(runId, "metrics-report")} className="rounded-md border border-sky-300/30 px-3 py-2 text-sky-100">
              metrics_report.json
            </a>
            <a href={runExportUrl(runId, "timeline")} className="rounded-md border border-orange-300/30 px-3 py-2 text-orange-100">
              timeline_export.json
            </a>
            <a href={runExportUrl(runId, "decision-log")} className="rounded-md border border-amber-300/30 px-3 py-2 text-amber-100">
              decision_log.json
            </a>
            <a href={runExportUrl(runId, "second-brain-candidates")} className="rounded-md border border-emerald-300/30 px-3 py-2 text-emerald-100">
              second_brain_candidates.json
            </a>
            <a href={runExportUrl(runId, "artifact-bundle")} className="rounded-md border border-amber-300/30 px-3 py-2 text-amber-100">
              artifact_bundle.json
            </a>
            <a href={runExportUrl(runId, "metrics-csv")} className="rounded-md border border-cyan-300/30 px-3 py-2 text-cyan-100">
              metrics.csv
            </a>
            <a href={runExportUrl(runId, "run-json")} className="rounded-md border border-lime-300/30 px-3 py-2 text-lime-100">
              run.json
            </a>
          </div>
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Cost" value={formatCurrency(readNumber(totals.cost_estimate))} />
        <MetricCard label="Tokens" value={formatInteger(readNumber(totals.total_tokens))} />
        <MetricCard label="Duration" value={`${formatInteger(readNumber(totals.duration_ms))} ms`} />
        <MetricCard label="Model Calls" value={formatInteger(readNumber(totals.model_call_count))} />
        <MetricCard label="Tool Calls" value={formatInteger(readNumber(totals.tool_call_count))} />
        <MetricCard label="Sandbox Commands" value={formatInteger(readNumber(totals.sandbox_command_count))} />
        <MetricCard label="Goals Validated" value={formatInteger(readNumber(totals.goals_validated))} />
        <MetricCard label="Goals Blocked" value={formatInteger(readNumber(totals.goals_blocked))} />
        <MetricCard label="Decisions" value={formatInteger(readNumber(totals.decision_count))} />
        <MetricCard label="Contradictions" value={formatInteger(readNumber(totals.contradiction_count))} />
        <MetricCard label="SB Updates" value={formatInteger(readNumber(totals.second_brain_updates))} />
        <MetricCard label="Context Compressions" value={formatInteger(readNumber(totals.context_compressions))} />
        <MetricCard label="Finalization" value={String(totals.finalization_status ?? "not_started")} />
        <MetricCard label="Final Report" value={totals.final_report_present ? "present" : "missing"} />
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <article className="rounded-lg border border-white/10 bg-[#0d1522]/90 p-5">
          <h2 className="text-lg font-semibold text-white">Model & Tool Metrics</h2>
          <div className="mt-4 grid gap-4">
            <JsonPanel title="Model metrics" value={modelMetrics} />
            <JsonPanel title="Tool metrics" value={toolMetrics} />
          </div>
        </article>

        <article className="rounded-lg border border-white/10 bg-[#0d1522]/90 p-5">
          <h2 className="text-lg font-semibold text-white">Sandbox & Repo</h2>
          <div className="mt-4">
            <JsonPanel title="Sandbox metrics" value={sandboxMetrics} />
          </div>
        </article>

        <article className="rounded-lg border border-white/10 bg-[#0d1522]/90 p-5">
          <h2 className="text-lg font-semibold text-white">Goals, Decisions, Quality</h2>
          <div className="mt-4 grid gap-4">
            <JsonPanel title="Goal metrics" value={goalMetrics} />
            <JsonPanel title="Decision metrics" value={decisionMetrics} />
            <JsonPanel title="Contradiction metrics" value={contradictionMetrics} />
            <JsonPanel title="Quality signal" value={qualitySignal} />
          </div>
        </article>

        <article className="rounded-lg border border-white/10 bg-[#0d1522]/90 p-5">
          <h2 className="text-lg font-semibold text-white">Second Brain & Context</h2>
          <div className="mt-4 grid gap-4">
            <JsonPanel title="Second Brain metrics" value={secondBrainMetrics} />
            <JsonPanel title="Context metrics" value={contextMetrics} />
          </div>
        </article>

        <article className="rounded-lg border border-white/10 bg-[#0d1522]/90 p-5">
          <h2 className="text-lg font-semibold text-white">Finalization</h2>
          <div className="mt-4">
            <JsonPanel title="Finalization metrics" value={finalizationMetrics} />
          </div>
        </article>
      </section>

      <section className="rounded-lg border border-white/10 bg-[#0d1522]/90 p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h2 className="text-lg font-semibold text-white">Metrics Snapshots</h2>
          <span className="text-sm text-slate-300">{formatInteger(data.snapshots.length)} snapshot(s)</span>
        </div>
        <div className="mt-4 overflow-x-auto">
          <table className="min-w-full divide-y divide-white/10 text-left text-sm">
            <thead className="bg-white/5 text-xs uppercase tracking-[0.22em] text-slate-300">
              <tr>
                <th className="px-4 py-3">Scope</th>
                <th className="px-4 py-3">Current</th>
                <th className="px-4 py-3">Contract</th>
                <th className="px-4 py-3">Source hash</th>
                <th className="px-4 py-3">Created</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {data.snapshots.map((snapshot) => (
                <tr key={snapshot.id}>
                  <td className="px-4 py-3 text-white">
                    {snapshot.scopeType ?? "legacy"}:{snapshot.scopeId ?? "n/a"}
                  </td>
                  <td className="px-4 py-3">
                    <StatusPill label={snapshot.isCurrent ? "current" : "historical"} />
                  </td>
                  <td className="px-4 py-3 text-slate-200">{snapshot.contractVersion ?? "legacy"}</td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-300">{snapshot.sourceHash ?? "n/a"}</td>
                  <td className="px-4 py-3 text-slate-200">{formatDateTime(snapshot.createdAt)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
