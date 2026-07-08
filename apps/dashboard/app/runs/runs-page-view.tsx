import Link from "next/link";
import { Run } from "@prisma/client";

import { MetricCard } from "@/components/metric-card";
import { StatusPill } from "@/components/status-pill";
import { formatCurrency, formatDateTime, formatDuration, formatInteger } from "@/lib/format";

type RunWithTokens = Run & {
  goals?: Array<{
    status: string;
    priority: string;
  }>;
  modelCalls: Array<{
    inputTokens: number | null;
    outputTokens: number | null;
    costEstimate?: unknown;
    latencyMs?: number | null;
  }>;
  metricsSnapshots?: Array<{
    metrics?: unknown;
    payload?: unknown;
  }>;
};

type RunsPageViewProps = {
  runs: RunWithTokens[];
};

function readTotals(run: RunWithTokens): Record<string, unknown> {
  const snapshot = run.metricsSnapshots?.[0];
  const value = snapshot?.metrics ?? snapshot?.payload;
  if (value && typeof value === "object" && !Array.isArray(value)) {
    const totals = (value as Record<string, unknown>).totals;
    if (totals && typeof totals === "object" && !Array.isArray(totals)) {
      return totals as Record<string, unknown>;
    }
  }
  return {};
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

export function RunsPageView({ runs }: RunsPageViewProps) {
  const completedRuns = runs.filter((run) => run.status === "COMPLETED").length;
  const failedRuns = runs.filter((run) => run.status === "FAILED").length;
  const totalTokens = runs.reduce((total, run) => {
    return (
      total +
      run.modelCalls.reduce((subTotal, call) => {
        return subTotal + (call.inputTokens ?? 0) + (call.outputTokens ?? 0);
      }, 0)
      );
    }, 0);
  const compareHref =
    runs.length >= 2
      ? `/runs/compare?run_ids=${runs
          .slice(0, 2)
          .map((run) => encodeURIComponent(run.id))
          .join("&run_ids=")}`
      : null;

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-6 px-6 py-8 lg:px-10">
      <section className="rounded-lg border border-white/10 bg-[#0d1522]/95 p-5 shadow-[0_24px_80px_-44px_rgba(2,8,20,0.95)]">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.24em] text-orange-200">
              Charlotte cockpit lab
            </p>
            <h1 className="mt-2 text-2xl font-semibold tracking-tight text-white">
              Runs observables
            </h1>
          </div>
          {compareHref ? (
            <Link
              href={compareHref}
              className="rounded-md border border-sky-300/30 px-3 py-2 text-sm font-medium text-sky-100"
            >
              Comparer les 2 derniers runs
            </Link>
          ) : null}
        </div>
        <div className="mt-5 grid gap-3 sm:grid-cols-3">
          <MetricCard label="Runs" value={formatInteger(runs.length)} />
          <MetricCard
            label="Completes"
            value={formatInteger(completedRuns)}
            hint={`${formatInteger(failedRuns)} failed`}
          />
          <MetricCard label="Tokens traces" value={formatInteger(totalTokens)} />
        </div>
      </section>

      <section className="overflow-hidden rounded-lg border border-white/10 bg-[#0d1522]/90 shadow-[0_32px_90px_-36px_rgba(2,8,20,0.95)]">
        <div className="flex items-center justify-between border-b border-white/10 px-6 py-5">
          <div>
            <h2 className="text-xl font-semibold text-white">Run registry</h2>
            <p className="mt-1 text-sm text-slate-300">
              Liste directe depuis PostgreSQL via Prisma, enrichie par les snapshots metrics courants.
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-white/10 text-left">
            <thead className="bg-white/5 text-xs font-semibold uppercase tracking-[0.28em] text-slate-300">
              <tr>
                <th className="px-6 py-4">Run</th>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4">Mode</th>
                <th className="px-6 py-4">Duration</th>
                <th className="px-6 py-4">Cost</th>
                <th className="px-6 py-4">Tokens</th>
                <th className="px-6 py-4">Goals</th>
                <th className="px-6 py-4">Signal</th>
                <th className="px-6 py-4">Stop</th>
                <th className="px-6 py-4">Last activity</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {runs.length === 0 ? (
                <tr>
                  <td className="px-6 py-10 text-sm text-slate-300" colSpan={10}>
                    Aucun run pour l’instant. Lance `POST /runs` pour remplir le cockpit.
                  </td>
                </tr>
              ) : (
                runs.map((run) => {
                  const totals = readTotals(run);
                  const tokens = run.modelCalls.reduce((total, call) => {
                    return total + (call.inputTokens ?? 0) + (call.outputTokens ?? 0);
                  }, 0);
                  const totalTokens = readNumber(totals.total_tokens) ?? tokens;
                  const totalCost = readNumber(totals.cost_estimate);
                  const validatedGoals =
                    readNumber(totals.goals_validated) ??
                    run.goals?.filter((goal) => goal.status === "VALIDATED").length ??
                    0;
                  const blockedGoals =
                    readNumber(totals.goals_blocked) ??
                    run.goals?.filter((goal) => goal.status === "BLOCKED").length ??
                    0;
                  const qualitySignal =
                    typeof totals.quality_signal === "string" ? totals.quality_signal : "unknown";

                  return (
                    <tr key={run.id} className="transition-colors hover:bg-white/5">
                      <td className="px-6 py-5">
                        <Link href={`/runs/${run.id}`} className="block">
                          <p className="font-medium text-white">{run.title}</p>
                          <p className="mt-1 max-w-xl text-sm text-slate-300">
                            {run.initialPrompt}
                          </p>
                        </Link>
                      </td>
                      <td className="px-6 py-5">
                        <StatusPill label={run.status} />
                      </td>
                      <td className="px-6 py-5 text-sm text-slate-200">{run.mode}</td>
                      <td className="px-6 py-5 text-sm text-slate-200">
                        {formatDuration(run.startedAt, run.endedAt)}
                      </td>
                      <td className="px-6 py-5 text-sm text-slate-200">{formatCurrency(totalCost)}</td>
                      <td className="px-6 py-5 text-sm text-slate-200">
                        {formatInteger(totalTokens)}
                      </td>
                      <td className="px-6 py-5 text-sm text-slate-200">
                        {formatInteger(validatedGoals)} / {formatInteger(blockedGoals)}
                      </td>
                      <td className="px-6 py-5">
                        <StatusPill label={qualitySignal} />
                      </td>
                      <td className="px-6 py-5 text-sm text-slate-200">
                        {run.stopReason ?? "n/a"}
                      </td>
                      <td className="px-6 py-5 text-sm text-slate-200">
                        {formatDateTime(run.updatedAt)}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
