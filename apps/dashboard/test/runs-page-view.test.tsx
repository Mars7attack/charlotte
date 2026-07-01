import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { RunsPageView } from "@/app/runs/runs-page-view";

describe("RunsPageView", () => {
  it("renders a run row without crashing", () => {
    render(
      <RunsPageView
        runs={[
          {
            id: "run-1",
            title: "Smoke Charlotte",
            initialPrompt: "Creer un mini-SaaS.",
            mode: "lab",
            status: "COMPLETED",
            globalGoal: "Bootstrap observable run",
            config: {},
            startedAt: new Date("2026-07-01T10:00:00Z"),
            endedAt: new Date("2026-07-01T10:02:00Z"),
            budgetTokens: null,
            budgetCost: null,
            budgetTimeSeconds: null,
            finalSummary: "ok",
            stopReason: null,
            createdAt: new Date("2026-07-01T10:00:00Z"),
            updatedAt: new Date("2026-07-01T10:02:00Z"),
            modelCalls: [{ inputTokens: 120, outputTokens: 80 }],
          } as never,
        ]}
      />,
    );

    expect(screen.getByText("Smoke Charlotte")).toBeInTheDocument();
    expect(screen.getByText(/Runs observables/)).toBeInTheDocument();
  });
});
