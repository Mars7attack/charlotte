import Link from "next/link";

import { MetricCard } from "@/components/metric-card";
import { StatusPill } from "@/components/status-pill";
import { formatCurrency, formatInteger } from "@/lib/format";
import { compareRuns, getLatestComparableRuns } from "@/lib/queries";

export const dynamic = "force-dynamic";

type ComparePageProps = {
  searchParams: Promise<{
    run_ids?: string | string[];
  }>;
};

type ComparableRun = Awaited<ReturnType<typeof compareRuns>>[number];

const COMPARISON_METRICS: Array<{
  key: string;
  label: string;
  direction: "lower" | "higher" | "neutral" | "quality";
  format?: "currency" | "integer" | "text";
}> = [
  { key: "cost_estimate", label: "Cost", direction: "lower", format: "currency" },
  { key: "duration_ms", label: "Duration ms", direction: "lower", format: "integer" },
  { key: "total_tokens", label: "Tokens", direction: "lower", format: "integer" },
  { key: "agent_session_count", label: "Agent sessions", direction: "neutral", format: "integer" },
  { key: "tool_call_count", label: "Tool calls", direction: "neutral", format: "integer" },
  { key: "model_call_count", label: "Model calls", direction: "neutral", format: "integer" },
  { key: "sandbox_session_count", label: "Sandbox sessions", direction: "neutral", format: "integer" },
  { key: "sandbox_command_count", label: "Sandbox commands", direction: "neutral", format: "integer" },
  { key: "goals_validated", label: "Goals validated", direction: "higher", format: "integer" },
  { key: "goals_blocked", label: "Goals blocked", direction: "lower", format: "integer" },
  { key: "decisions_validated", label: "Decisions validated", direction: "neutral", format: "integer" },
  { key: "decisions_superseded", label: "Decisions superseded", direction: "lower", format: "integer" },
  { key: "contradiction_count", label: "Contradictions", direction: "lower", format: "integer" },
  { key: "quality_signal", label: "Quality signal", direction: "quality", format: "text" },
];

function metricsFor(run: ComparableRun): Record<string, unknown> {
  const snapshot = run.metricsSnapshots[0];
  const raw = snapshot?.metrics ?? snapshot?.payload;
  if (raw && typeof raw === "object" && !Array.isArray(raw)) {
    const totals = (raw as Record<string, unknown>).totals;
    if (totals && typeof totals === "object" && !Array.isArray(totals)) {
      return totals as Record<string, unknown>;
    }
  }
  return {
    cost_estimate: run.modelCalls.reduce((total, call) => total + (readNumber(call.costEstimate) ?? 0), 0),
    duration_ms:
      run.startedAt && run.endedAt
        ? Math.max(0, run.endedAt.getTime() - run.startedAt.getTime())
        : null,
    total_tokens: run.modelCalls.reduce(
      (total, call) => total + (call.inputTokens ?? 0) + (call.outputTokens ?? 0),
      0,
    ),
    agent_session_count: run.agentSessions.length,
    tool_call_count: run.toolCalls.length,
    model_call_count: run.modelCalls.length,
    sandbox_session_count: run.sandboxSessions.length,
    sandbox_command_count: run.sandboxSessions.reduce(
      (total, sandbox) => total + sandbox.commands.length,
      0,
    ),
    goals_validated: run.goals.filter((goal) => goal.status === "VALIDATED").length,
    goals_blocked: run.goals.filter((goal) => goal.status === "BLOCKED").length,
    decisions_validated: run.decisions.filter((decision) => decision.status === "VALIDATED").length,
    decisions_superseded: run.decisions.filter((decision) => decision.status === "SUPERSEDED").length,
    contradiction_count: contradictionCount(run),
    quality_signal: qualitySignal(run),
  };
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

function formatMetric(value: unknown, format: "currency" | "integer" | "text" = "integer") {
  if (format === "currency") {
    return formatCurrency(readNumber(value));
  }
  if (format === "text") {
    return String(value ?? "unknown");
  }
  return formatInteger(readNumber(value));
}

function contradictionCount(run: ComparableRun): number {
  const payloads: unknown[] = [
    ...run.agentSessions.map((session) => session.outputPayload),
    ...run.decisions.flatMap((decision) => [decision.payload, decision.arbitrationPayload]),
    ...run.discussions.flatMap((discussion) => [discussion.summary, discussion.decisionOutput]),
  ];
  return payloads.reduce<number>((total, payload) => total + countContradictions(payload), 0);
}

function countContradictions(value: unknown): number {
  if (Array.isArray(value)) {
    return value.reduce((total, item) => total + countContradictions(item), 0);
  }
  if (!value || typeof value !== "object") {
    return 0;
  }
  return Object.entries(value as Record<string, unknown>).reduce((total, [key, item]) => {
    const keyLower = key.toLowerCase();
    if (keyLower.includes("contradiction")) {
      if (Array.isArray(item)) {
        return total + item.length;
      }
      if (item && typeof item === "object") {
        return total + Math.max(1, countContradictions(item));
      }
      return total;
    }
    return total + countContradictions(item);
  }, 0);
}

function qualitySignal(run: ComparableRun): string {
  if (run.status === "FAILED") {
    return "failed";
  }
  const blockedRequiredGoal = run.goals.some(
    (goal) => goal.priority === "REQUIRED" && goal.status === "BLOCKED",
  );
  if (blockedRequiredGoal) {
    return "blocked";
  }
  const reviewSignals = run.agentSessions
    .map((session) => session.qualitySignal)
    .filter((signal): signal is string => Boolean(signal));
  if (reviewSignals.some((signal) => ["blocked", "failed", "critical"].includes(signal))) {
    return "blocked";
  }
  const hasRuntimeIssue =
    run.modelCalls.some((call) => call.status === "FAILED") ||
    run.toolCalls.some((call) => ["FAILED", "DENIED"].includes(call.status)) ||
    run.sandboxSessions.some((sandbox) => sandbox.commands.some((command) => (command.exitCode ?? 0) !== 0));
  if (
    hasRuntimeIssue ||
    contradictionCount(run) > 0 ||
    reviewSignals.some((signal) => ["needs_revision", "needs_arbitration", "watch"].includes(signal))
  ) {
    return "watch";
  }
  return run.status === "COMPLETED" ? "healthy" : run.status.toLowerCase();
}

function trend(base: unknown, value: unknown, direction: "lower" | "higher" | "neutral" | "quality") {
  if (direction === "neutral") {
    return "neutral";
  }
  if (direction === "quality") {
    return "unknown";
  }
  const baseNumber = readNumber(base);
  const valueNumber = readNumber(value);
  if (baseNumber === null || valueNumber === null || baseNumber === valueNumber) {
    return "neutral";
  }
  const delta = valueNumber - baseNumber;
  return direction === "lower" ? (delta < 0 ? "better" : "worse") : delta > 0 ? "better" : "worse";
}

export default async function ComparePage({ searchParams }: ComparePageProps) {
  const params = await searchParams;
  const rawIds = Array.isArray(params.run_ids) ? params.run_ids : params.run_ids ? [params.run_ids] : [];
  const runIds = rawIds.flatMap((entry) => entry.split(",").map((value) => value.trim()).filter(Boolean));
  const runs = runIds.length >= 2 ? await compareRuns(runIds) : await getLatestComparableRuns(2);
  const baseRun = runs[0];

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-6 px-6 py-8 lg:px-10">
      <section className="rounded-lg border border-white/10 bg-[#0d1522]/95 p-5">
        <Link href="/runs" className="text-sm font-medium text-sky-200 hover:text-sky-100">
          Retour aux runs
        </Link>
        <div className="mt-4 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="text-xs uppercase tracking-[0.24em] text-sky-200">Run comparison</p>
            <h1 className="mt-2 text-2xl font-semibold text-white">Comparaison simple</h1>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <MetricCard label="Runs" value={formatInteger(runs.length)} />
            <MetricCard
              label="Snapshots"
              value={formatInteger(runs.filter((run) => run.metricsSnapshots.length > 0).length)}
            />
          </div>
        </div>
      </section>

      {runs.length < 2 ? (
        <section className="rounded-lg border border-white/10 bg-[#0d1522]/90 p-5 text-sm text-slate-300">
          Il faut au moins deux runs pour afficher une comparaison.
        </section>
      ) : (
        <section className="overflow-hidden rounded-lg border border-white/10 bg-[#0d1522]/90">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-white/10 text-left text-sm">
              <thead className="bg-white/5 text-xs uppercase tracking-[0.22em] text-slate-300">
                <tr>
                  <th className="px-4 py-3">Metric</th>
                  {runs.map((run) => (
                    <th key={run.id} className="px-4 py-3">
                      {run.title}
                    </th>
                  ))}
                  <th className="px-4 py-3">Trend vs base</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {COMPARISON_METRICS.map((metric) => {
                  const baseValue = baseRun ? metricsFor(baseRun)[metric.key] : null;
                  const lastRun = runs[runs.length - 1];
                  const lastValue = lastRun ? metricsFor(lastRun)[metric.key] : null;
                  return (
                    <tr key={metric.key}>
                      <td className="px-4 py-3 font-medium text-white">{metric.label}</td>
                      {runs.map((run) => (
                        <td key={run.id} className="px-4 py-3 text-slate-200">
                          {formatMetric(metricsFor(run)[metric.key], metric.format)}
                        </td>
                      ))}
                      <td className="px-4 py-3">
                        <StatusPill label={trend(baseValue, lastValue, metric.direction)} />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </main>
  );
}
