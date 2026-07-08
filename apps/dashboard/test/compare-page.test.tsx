import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/queries", () => ({
  compareRuns: vi.fn(),
  getLatestComparableRuns: vi.fn(),
}));

import { compareRuns } from "@/lib/queries";

afterEach(() => {
  cleanup();
});

describe("ComparePage", () => {
  it("renders simple run comparison from current snapshots", async () => {
    vi.mocked(compareRuns).mockResolvedValue([
      {
        id: "run-1",
        title: "Run A",
        metricsSnapshots: [
          {
            metrics: {
              totals: {
                cost_estimate: 0.002,
                total_tokens: 200,
                goals_validated: 1,
                goals_blocked: 0,
                quality_signal: "healthy",
              },
            },
            payload: {},
          },
        ],
      },
      {
        id: "run-2",
        title: "Run B",
        metricsSnapshots: [
          {
            metrics: {
              totals: {
                cost_estimate: 0.001,
                total_tokens: 160,
                goals_validated: 1,
                goals_blocked: 0,
                quality_signal: "healthy",
              },
            },
            payload: {},
          },
        ],
      },
    ] as never);

    const { default: ComparePage } = await import("@/app/runs/compare/page");
    render(
      await ComparePage({
        searchParams: Promise.resolve({ run_ids: ["run-1", "run-2"] }),
      }),
    );

    expect(screen.getByRole("heading", { name: "Comparaison simple" })).toBeInTheDocument();
    expect(screen.getByText("Run A")).toBeInTheDocument();
    expect(screen.getByText("Run B")).toBeInTheDocument();
    expect(screen.getByText("Cost")).toBeInTheDocument();
    expect(screen.getByText("Goals validated")).toBeInTheDocument();
  });

  it("derives comparison fallback signals when snapshots are missing", async () => {
    vi.mocked(compareRuns).mockResolvedValue([
      {
        id: "run-1",
        title: "Run A",
        status: "COMPLETED",
        startedAt: new Date("2026-07-01T10:00:00Z"),
        endedAt: new Date("2026-07-01T10:01:00Z"),
        metricsSnapshots: [],
        modelCalls: [{ inputTokens: 100, outputTokens: 20, costEstimate: "0.001", status: "COMPLETED" }],
        agentSessions: [
          {
            id: "session-1",
            outputPayload: { contradictions: [{ id: "c1" }] },
            qualitySignal: "needs_revision",
            reviewKind: "artifact_review",
            validationStatus: "VALID",
          },
        ],
        toolCalls: [{ id: "tool-1", status: "COMPLETED" }],
        sandboxSessions: [{ id: "sandbox-1", commands: [{ id: "command-1", exitCode: 0 }] }],
        goals: [{ status: "VALIDATED", priority: "REQUIRED" }],
        decisions: [{ status: "VALIDATED", payload: {}, arbitrationPayload: null }],
        discussions: [{ summary: {}, decisionOutput: {} }],
      },
      {
        id: "run-2",
        title: "Run B",
        status: "COMPLETED",
        startedAt: new Date("2026-07-01T10:00:00Z"),
        endedAt: new Date("2026-07-01T10:01:30Z"),
        metricsSnapshots: [],
        modelCalls: [{ inputTokens: 90, outputTokens: 20, costEstimate: "0.001", status: "COMPLETED" }],
        agentSessions: [],
        toolCalls: [],
        sandboxSessions: [],
        goals: [{ status: "VALIDATED", priority: "REQUIRED" }],
        decisions: [],
        discussions: [],
      },
    ] as never);

    const { default: ComparePage } = await import("@/app/runs/compare/page");
    render(
      await ComparePage({
        searchParams: Promise.resolve({ run_ids: ["run-1", "run-2"] }),
      }),
    );

    expect(screen.getByText("Contradictions")).toBeInTheDocument();
    expect(screen.getByText("Quality signal")).toBeInTheDocument();
    expect(screen.getByText("watch")).toBeInTheDocument();
    expect(screen.getByText("healthy")).toBeInTheDocument();
  });
});
