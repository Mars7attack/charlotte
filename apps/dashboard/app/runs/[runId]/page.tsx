import { notFound } from "next/navigation";

import { RunDetailPageView } from "@/app/runs/[runId]/run-detail-page-view";
import { getRunDetail } from "@/lib/queries";

export const dynamic = "force-dynamic";

type RunDetailPageProps = {
  params: Promise<{
    runId: string;
  }>;
};

export default async function RunDetailPage({ params }: RunDetailPageProps) {
  const { runId } = await params;
  const run = await getRunDetail(runId);

  if (!run) {
    notFound();
  }

  return <RunDetailPageView run={run} />;
}
