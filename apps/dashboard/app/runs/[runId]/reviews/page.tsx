import Link from "next/link";
import { notFound } from "next/navigation";

import { ReviewQualityBoard } from "@/components/reviews/review-quality-board";
import { formatInteger } from "@/lib/format";
import { getRunArbitrations, getRunDetail, getRunReviews } from "@/lib/queries";

export const dynamic = "force-dynamic";

type ReviewsPageProps = {
  params: Promise<{
    runId: string;
  }>;
};

export default async function ReviewsPage({ params }: ReviewsPageProps) {
  const { runId } = await params;
  const [run, reviews, arbitrations] = await Promise.all([
    getRunDetail(runId),
    getRunReviews(runId),
    getRunArbitrations(runId),
  ]);

  if (!run) {
    notFound();
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-6 py-10 lg:px-10">
      <section className="rounded-[34px] border border-white/10 bg-[linear-gradient(155deg,_rgba(11,27,31,0.98),_rgba(10,14,22,0.98)),radial-gradient(circle_at_top_right,_rgba(34,211,238,0.17),_transparent_40%)] p-8">
        <Link href={`/runs/${runId}`} className="text-sm font-medium text-cyan-200 hover:text-cyan-100">
          ← Retour au run
        </Link>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.28em] text-cyan-200">
              Reviews & Arbitration
            </p>
            <h1 className="mt-2 text-3xl font-semibold text-white">{run.title}</h1>
            <p className="mt-2 max-w-3xl text-sm leading-7 text-slate-300">
              Boucle qualite et readiness: reviews structurees, quality signals, contradictions,
              demandes de revision et arbitrages Project Director sur les artifacts et livrables V1.
            </p>
          </div>
          <div className="flex flex-wrap gap-3 text-sm text-slate-300">
            <span>{formatInteger(reviews.length)} review(s)</span>
            <span>{formatInteger(arbitrations.length)} arbitration(s)</span>
          </div>
        </div>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link
            href={`/runs/${runId}/discussions`}
            className="rounded-full border border-lime-300/30 px-4 py-2 text-sm font-medium text-lime-100"
          >
            Discussions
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

      <ReviewQualityBoard runId={runId} reviews={reviews} arbitrations={arbitrations} />
    </main>
  );
}
