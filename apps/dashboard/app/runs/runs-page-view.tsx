import Link from "next/link";
import { Run } from "@prisma/client";

import { MetricCard } from "@/components/metric-card";
import { StatusPill } from "@/components/status-pill";
import { formatDateTime, formatDuration, formatInteger } from "@/lib/format";

type RunWithTokens = Run & {
  modelCalls: Array<{
    inputTokens: number | null;
    outputTokens: number | null;
  }>;
};

type RunsPageViewProps = {
  runs: RunWithTokens[];
};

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

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-10 px-6 py-10 lg:px-10">
      <section className="grid gap-8 rounded-[36px] border border-white/10 bg-[radial-gradient(circle_at_top_left,_rgba(242,118,73,0.24),_transparent_28%),linear-gradient(145deg,_rgba(15,23,42,0.95),_rgba(8,13,22,0.98))] p-8 shadow-[0_40px_120px_-40px_rgba(3,7,18,0.95)] lg:grid-cols-[2fr_1fr]">
        <div className="space-y-5">
          <p className="text-xs font-semibold uppercase tracking-[0.35em] text-orange-200">
            Charlotte cockpit lab
          </p>
          <h1 className="max-w-3xl text-4xl font-semibold tracking-tight text-white sm:text-5xl">
            Runs observables de la thin slice Phase 01.
          </h1>
          <p className="max-w-2xl text-base leading-8 text-slate-300">
            Vue laboratoire minimale pour verifier l’enchainement API, worker, graph,
            appels modeles, sandbox smoke et memory smoke sans bruit marketing.
          </p>
        </div>
        <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-1">
          <MetricCard label="Runs" value={formatInteger(runs.length)} />
          <MetricCard
            label="Completes"
            value={formatInteger(completedRuns)}
            hint={`${formatInteger(failedRuns)} failed`}
          />
          <MetricCard label="Tokens traces" value={formatInteger(totalTokens)} />
        </div>
      </section>

      <section className="overflow-hidden rounded-[32px] border border-white/10 bg-[#0d1522]/90 shadow-[0_32px_90px_-36px_rgba(2,8,20,0.95)]">
        <div className="flex items-center justify-between border-b border-white/10 px-6 py-5">
          <div>
            <h2 className="text-xl font-semibold text-white">Run registry</h2>
            <p className="mt-1 text-sm text-slate-300">
              Liste directe depuis PostgreSQL via Prisma.
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-white/10 text-left">
            <thead className="bg-white/5 text-xs font-semibold uppercase tracking-[0.28em] text-slate-300">
              <tr>
                <th className="px-6 py-4">Run</th>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4">Created</th>
                <th className="px-6 py-4">Duration</th>
                <th className="px-6 py-4">Tokens</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {runs.length === 0 ? (
                <tr>
                  <td className="px-6 py-10 text-sm text-slate-300" colSpan={5}>
                    Aucun run pour l’instant. Lance `POST /runs` pour remplir le cockpit.
                  </td>
                </tr>
              ) : (
                runs.map((run) => {
                  const tokens = run.modelCalls.reduce((total, call) => {
                    return total + (call.inputTokens ?? 0) + (call.outputTokens ?? 0);
                  }, 0);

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
                      <td className="px-6 py-5 text-sm text-slate-200">
                        {formatDateTime(run.createdAt)}
                      </td>
                      <td className="px-6 py-5 text-sm text-slate-200">
                        {formatDuration(run.startedAt, run.endedAt)}
                      </td>
                      <td className="px-6 py-5 text-sm text-slate-200">
                        {formatInteger(tokens)}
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
