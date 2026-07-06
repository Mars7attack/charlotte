import Link from "next/link";
import { notFound } from "next/navigation";

import { TimelineFeed } from "@/components/timeline/timeline-feed";
import { getRunDetail } from "@/lib/queries";

export const dynamic = "force-dynamic";

type TimelinePageProps = {
  params: Promise<{
    runId: string;
  }>;
};

export default async function TimelinePage({ params }: TimelinePageProps) {
  const { runId } = await params;
  const run = await getRunDetail(runId);

  if (!run) {
    notFound();
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-6 py-10 lg:px-10">
      <section className="rounded-[34px] border border-white/10 bg-[linear-gradient(155deg,_rgba(17,24,39,0.98),_rgba(10,14,24,0.98)),radial-gradient(circle_at_top_right,_rgba(249,115,22,0.16),_transparent_40%)] p-8">
        <Link href={`/runs/${runId}`} className="text-sm font-medium text-orange-200 hover:text-orange-100">
          ← Retour au run
        </Link>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.28em] text-orange-200">Timeline</p>
            <h1 className="mt-2 text-3xl font-semibold text-white">{run.title}</h1>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              href={`/runs/${runId}/goals`}
              className="rounded-full border border-orange-300/30 px-4 py-2 text-sm font-medium text-orange-100"
            >
              Voir les goals
            </Link>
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
            <Link
              href={`/runs/${runId}/discussions`}
              className="rounded-full border border-lime-300/30 px-4 py-2 text-sm font-medium text-lime-100"
            >
              Voir les discussions
            </Link>
          </div>
        </div>
      </section>

      <TimelineFeed
        events={run.events}
        triggers={run.triggers}
        workflowActions={run.workflowActions}
        decisions={run.decisions}
        workSessions={run.workSessions}
        artifacts={run.artifacts}
        reviewSessions={run.agentSessions.filter((session) => {
          const contract = session.outputContract?.toLowerCase();
          return contract === "review_report" || Boolean(session.reviewKind) || Boolean(session.qualitySignal);
        })}
      />
    </main>
  );
}
