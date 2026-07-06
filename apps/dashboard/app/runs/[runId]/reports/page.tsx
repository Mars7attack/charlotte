import Link from "next/link";
import { notFound } from "next/navigation";

import { JsonPanel } from "@/components/json-panel";
import { StatusPill } from "@/components/status-pill";
import { formatDateTime } from "@/lib/format";
import { getRunDetail, getRunReports } from "@/lib/queries";

export const dynamic = "force-dynamic";

type ReportsPageProps = {
  params: Promise<{
    runId: string;
  }>;
};

export default async function ReportsPage({ params }: ReportsPageProps) {
  const { runId } = await params;
  const [run, reports] = await Promise.all([getRunDetail(runId), getRunReports(runId)]);

  if (!run) {
    notFound();
  }

  const reportCards = [
    ...reports.agentSessions
      .filter((session) => session.outputPayload)
      .map((session) => ({
        id: session.id,
        label: session.outputContract ?? "agent_output",
        status: session.validationStatus ?? "UNKNOWN",
        createdAt: session.createdAt,
        payload: session.outputPayload,
        errors: session.validationErrors,
        role: session.agent?.role ?? "unknown",
      })),
    ...reports.workSessions
      .filter((session) => session.rollupReport)
      .map((session) => ({
        id: session.id,
        label: "supervisor_rollup_report",
        status: "VALID",
        createdAt: session.createdAt,
        payload: session.rollupReport,
        errors: [],
        role: session.ownerAgent?.role ?? "unknown",
      })),
  ];

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-6 py-10 lg:px-10">
      <section className="rounded-[34px] border border-white/10 bg-[linear-gradient(155deg,_rgba(28,15,26,0.98),_rgba(10,14,22,0.98)),radial-gradient(circle_at_top_right,_rgba(244,114,182,0.16),_transparent_40%)] p-8">
        <Link href={`/runs/${runId}`} className="text-sm font-medium text-rose-200 hover:text-rose-100">
          ← Retour au run
        </Link>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.28em] text-rose-200">Reports</p>
            <h1 className="mt-2 text-3xl font-semibold text-white">{run.title}</h1>
            <p className="mt-2 text-sm text-slate-300">
              Rollups Product / CTO / Marketing, rapports de review et decisions persistantes qui alimentent les artifacts V1.
            </p>
          </div>
          <Link
            href={`/runs/${runId}/artifacts`}
            className="rounded-full border border-amber-300/30 px-4 py-2 text-sm font-medium text-amber-100"
          >
            Voir les artifacts
          </Link>
          <Link
            href={`/runs/${runId}/reviews`}
            className="rounded-full border border-cyan-300/30 px-4 py-2 text-sm font-medium text-cyan-100"
          >
            Voir les reviews
          </Link>
        </div>
      </section>

      <section className="space-y-6">
        {reportCards.map((report) => (
          <article key={report.id} className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6">
            <div className="flex flex-wrap items-center gap-3">
              <StatusPill label={report.label} />
              <StatusPill label={report.status} />
              <StatusPill label={report.role} />
              <span className="text-sm text-slate-300">{formatDateTime(report.createdAt)}</span>
            </div>
            <div className="mt-4 grid gap-4 lg:grid-cols-2">
              <JsonPanel title="Payload" value={report.payload} />
              <JsonPanel title="Validation errors" value={report.errors} />
            </div>
          </article>
        ))}
      </section>

      <section className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6">
        <h2 className="text-xl font-semibold text-white">Decision Packets</h2>
        <div className="mt-3 flex flex-wrap gap-3">
          <Link
            href={`/runs/${runId}/reviews`}
            className="rounded-full border border-cyan-300/30 px-4 py-2 text-sm font-medium text-cyan-100"
          >
            Reviews sources
          </Link>
          <Link
            href={`/runs/${runId}/discussions`}
            className="rounded-full border border-lime-300/30 px-4 py-2 text-sm font-medium text-lime-100"
          >
            Discussions sources
          </Link>
        </div>
        <div className="mt-5 grid gap-4 lg:grid-cols-2">
          {reports.decisions.map((decision) => (
            <JsonPanel
              key={decision.id}
              title={`${decision.ownerAgent?.role ?? "agent"} · ${decision.title}`}
              value={{
                id: decision.id,
                decisionType: decision.decisionType,
                status: decision.status,
                sourceAgentSessionId: decision.sourceAgentSessionId,
                sourceWorkSessionId: decision.sourceWorkSessionId,
                sourceDiscussionId: decision.sourceDiscussionId,
                sourceArbitrationAgentSessionId: decision.sourceArbitrationAgentSessionId,
                impactedArtifacts: decision.impactedArtifacts,
                impactedGoals: decision.impactedGoals,
                rationale: decision.rationale,
                payload: decision.payload,
              }}
            />
          ))}
        </div>
      </section>
    </main>
  );
}
