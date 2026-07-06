import Link from "next/link";
import { notFound } from "next/navigation";

import { JsonPanel } from "@/components/json-panel";
import { StatusPill } from "@/components/status-pill";
import { formatInteger } from "@/lib/format";
import { getRunAgents, getRunDetail } from "@/lib/queries";

export const dynamic = "force-dynamic";

type AgentsPageProps = {
  params: Promise<{
    runId: string;
  }>;
};

export default async function AgentsPage({ params }: AgentsPageProps) {
  const { runId } = await params;
  const [run, agents] = await Promise.all([getRunDetail(runId), getRunAgents(runId)]);

  if (!run) {
    notFound();
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-6 py-10 lg:px-10">
      <section className="rounded-[34px] border border-white/10 bg-[linear-gradient(155deg,_rgba(14,28,29,0.98),_rgba(8,16,20,0.98)),radial-gradient(circle_at_top_right,_rgba(16,185,129,0.18),_transparent_40%)] p-8">
        <Link href={`/runs/${runId}`} className="text-sm font-medium text-emerald-200 hover:text-emerald-100">
          ← Retour au run
        </Link>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.28em] text-emerald-200">Agents</p>
            <h1 className="mt-2 text-3xl font-semibold text-white">{run.title}</h1>
            <p className="mt-2 text-sm text-slate-300">
              Agents actifs, dont le domaine marketing Phase 06, leurs sessions associees et les signaux d’execution du run.
            </p>
          </div>
          <Link
            href={`/runs/${runId}/artifacts`}
            className="rounded-full border border-amber-300/30 px-4 py-2 text-sm font-medium text-amber-100"
          >
            Voir les artifacts
          </Link>
        </div>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        {agents.map((agent) => {
          const totalSessions = agent.sessions.length;
          const totalTokens = agent.sessions.reduce(
            (total, session) =>
              total +
              session.modelCalls.reduce(
                (sessionTotal, call) => sessionTotal + (call.inputTokens ?? 0) + (call.outputTokens ?? 0),
                0,
              ),
            0,
          );
          return (
            <article key={agent.id} className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6">
              <div className="flex flex-wrap items-center gap-3">
                <StatusPill label={agent.role} />
                <StatusPill label={agent.isActive ? "active" : "disabled"} />
              </div>
              <h2 className="mt-4 text-xl font-semibold text-white">{agent.label}</h2>
              <p className="mt-2 text-sm text-slate-300">
                {formatInteger(totalSessions)} session(s) · {formatInteger(totalTokens)} tokens traces
              </p>
              <div className="mt-4 grid gap-4">
                <JsonPanel title="Config" value={agent.config} />
                <JsonPanel
                  title="Sessions"
                  value={agent.sessions.map((session) => ({
                    id: session.id,
                    status: session.status,
                    outputContract: session.outputContract,
                    validationStatus: session.validationStatus,
                    workSessionId: session.workSessionId,
                  }))}
                />
              </div>
            </article>
          );
        })}
      </section>
    </main>
  );
}
