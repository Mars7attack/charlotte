import { RunsPageView } from "@/app/runs/runs-page-view";
import { listRuns } from "@/lib/queries";

export const dynamic = "force-dynamic";

export default async function RunsPage() {
  const runs = await listRuns();

  return <RunsPageView runs={runs} />;
}
