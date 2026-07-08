import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/queries", () => ({
  getRunMetrics: vi.fn(),
}));

import { getRunMetrics } from "@/lib/queries";

afterEach(() => {
  cleanup();
});

describe("MetricsPage", () => {
  it("renders metrics snapshots and exports", async () => {
    vi.mocked(getRunMetrics).mockResolvedValue({
      run: {
        id: "run-1",
        title: "Phase 09 Metrics Smoke",
      },
      currentSnapshot: {
        id: "metrics-1",
      },
      snapshots: [
        {
          id: "metrics-1",
          scopeType: "run",
          scopeId: "run-1",
          isCurrent: true,
          contractVersion: "phase10.v1",
          sourceHash: "source-hash",
          createdAt: new Date("2026-07-07T10:00:00Z"),
        },
      ],
      metrics: {
        totals: {
          cost_estimate: 0.001,
          total_tokens: 150,
          duration_ms: 1200,
          model_call_count: 1,
          tool_call_count: 1,
          sandbox_command_count: 1,
          goals_validated: 1,
          goals_blocked: 0,
          decision_count: 1,
          contradiction_count: 0,
          second_brain_updates: 1,
          context_compressions: 1,
          finalization_status: "finalized",
          final_report_present: true,
        },
        model_metrics: { call_count: 1 },
        tool_metrics: { call_count: 1 },
        sandbox_metrics: { command_count: 1 },
        goal_metrics: { validated: 1 },
        decision_metrics: { decision_count: 1 },
        contradiction_metrics: { contradiction_count: 0 },
        second_brain_metrics: { update_count: 1 },
        context_metrics: { context_compressions: 1 },
        finalization_metrics: { latest_status: "finalized", final_report_present: true },
        quality_signal: { signal: "healthy" },
      },
    } as never);

    const { default: MetricsPage } = await import("@/app/runs/[runId]/metrics/page");
    render(await MetricsPage({ params: Promise.resolve({ runId: "run-1" }) }));

    expect(screen.getByRole("heading", { name: "Phase 09 Metrics Smoke" })).toBeInTheDocument();
    expect(screen.getByText("metrics_report.json")).toBeInTheDocument();
    expect(screen.getByText("timeline_export.json")).toBeInTheDocument();
    expect(screen.getByText("artifact_bundle.json")).toBeInTheDocument();
    expect(screen.getByText("Finalization metrics")).toBeInTheDocument();
    expect(screen.getByText("Metrics Snapshots")).toBeInTheDocument();
    expect(screen.getByText("phase10.v1")).toBeInTheDocument();
  });
});
