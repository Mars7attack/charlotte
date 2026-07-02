import Link from "next/link";
import { notFound } from "next/navigation";

import { DiscussionBoard } from "@/components/discussions/discussion-board";
import { formatInteger } from "@/lib/format";
import { getRunDetail, getRunDiscussions } from "@/lib/queries";

export const dynamic = "force-dynamic";

type DiscussionsPageProps = {
  params: Promise<{
    runId: string;
  }>;
};

export default async function DiscussionsPage({ params }: DiscussionsPageProps) {
  const { runId } = await params;
  const [run, discussions] = await Promise.all([
    getRunDetail(runId),
    getRunDiscussions(runId),
  ]);

  if (!run) {
    notFound();
  }

  const roundCount = discussions.reduce(
    (total, discussion) => total + discussion.rounds.length,
    0,
  );

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-6 py-10 lg:px-10">
      <section className="rounded-[34px] border border-white/10 bg-[linear-gradient(155deg,_rgba(19,29,14,0.98),_rgba(10,14,22,0.98)),radial-gradient(circle_at_top_right,_rgba(163,230,53,0.16),_transparent_40%)] p-8">
        <Link href={`/runs/${runId}`} className="text-sm font-medium text-lime-200 hover:text-lime-100">
          ← Retour au run
        </Link>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.28em] text-lime-200">
              Discussions
            </p>
            <h1 className="mt-2 text-3xl font-semibold text-white">{run.title}</h1>
            <p className="mt-2 max-w-3xl text-sm leading-7 text-slate-300">
              Discussions bornees Product / CTO / Review / Project Director avec rounds,
              synthese, decisions liees et signaux d&apos;arbitrage.
            </p>
          </div>
          <div className="flex flex-wrap gap-3 text-sm text-slate-300">
            <span>{formatInteger(discussions.length)} discussion(s)</span>
            <span>{formatInteger(roundCount)} round(s)</span>
          </div>
        </div>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link
            href={`/runs/${runId}/reviews`}
            className="rounded-full border border-cyan-300/30 px-4 py-2 text-sm font-medium text-cyan-100"
          >
            Reviews & arbitration
          </Link>
          <Link
            href={`/runs/${runId}/artifacts`}
            className="rounded-full border border-amber-300/30 px-4 py-2 text-sm font-medium text-amber-100"
          >
            Artifacts & revisions
          </Link>
          <Link
            href={`/runs/${runId}/timeline`}
            className="rounded-full border border-orange-300/30 px-4 py-2 text-sm font-medium text-orange-100"
          >
            Timeline
          </Link>
        </div>
      </section>

      <DiscussionBoard runId={runId} discussions={discussions} />
    </main>
  );
}
