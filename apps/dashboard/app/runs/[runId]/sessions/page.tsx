import Link from "next/link";
import { notFound } from "next/navigation";

import { JsonPanel } from "@/components/json-panel";
import { StatusPill } from "@/components/status-pill";
import { formatDateTime } from "@/lib/format";
import { getRunDetail } from "@/lib/queries";

export const dynamic = "force-dynamic";

type SessionsPageProps = {
  params: Promise<{
    runId: string;
  }>;
};

export default async function SessionsPage({ params }: SessionsPageProps) {
  const { runId } = await params;
  const run = await getRunDetail(runId);

  if (!run) {
    notFound();
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-6 py-10 lg:px-10">
      <section className="rounded-[34px] border border-white/10 bg-[linear-gradient(155deg,_rgba(11,27,31,0.98),_rgba(8,14,22,0.98)),radial-gradient(circle_at_top_right,_rgba(20,184,166,0.18),_transparent_40%)] p-8">
        <Link href={`/runs/${runId}`} className="text-sm font-medium text-teal-200 hover:text-teal-100">
          ← Retour au run
        </Link>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.28em] text-teal-200">Sessions</p>
            <h1 className="mt-2 text-3xl font-semibold text-white">{run.title}</h1>
            <p className="mt-2 text-sm text-slate-300">
              Work Sessions specialisees, y compris marketing Phase 06, et Agent Sessions qui en derivent.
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

      <section className="space-y-6">
        {run.workSessions.map((workSession) => {
          const relatedAgentSessions = run.agentSessions.filter(
            (agentSession) => agentSession.workSessionId === workSession.id,
          );
          return (
            <article key={workSession.id} className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6">
              <div className="flex flex-wrap items-center gap-3">
                <StatusPill label={workSession.sessionType ?? "work_session"} />
                <StatusPill label={workSession.status} />
                <span className="text-sm text-slate-300">{formatDateTime(workSession.createdAt)}</span>
              </div>
              <h2 className="mt-4 text-xl font-semibold text-white">{workSession.title}</h2>
              <p className="mt-2 text-sm text-slate-300">
                Domaine: {workSession.domain ?? "n/a"} · Goal {workSession.goalId}
              </p>
              <div className="mt-4 grid gap-4 lg:grid-cols-2">
                <JsonPanel
                  title="Work Session"
                  value={{
                    id: workSession.id,
                    workflowActionId: workSession.workflowActionId,
                    inputContextPackId: workSession.inputContextPackId,
                    summary: workSession.summary,
                    rollupReport: workSession.rollupReport,
                  }}
                />
                <JsonPanel
                  title="Agent Sessions"
                  value={relatedAgentSessions.map((agentSession) => ({
                    id: agentSession.id,
                    role: agentSession.agent?.role,
                    outputContract: agentSession.outputContract,
                    validationStatus: agentSession.validationStatus,
                    modelCallIds: agentSession.modelCalls.map((call) => call.id),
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
