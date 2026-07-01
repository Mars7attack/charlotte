import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...props
  }: React.AnchorHTMLAttributes<HTMLAnchorElement> & { href: string }) => (
    <a href={href} {...props}>
      {children}
    </a>
  ),
}));

vi.mock("next/navigation", () => ({
  notFound: vi.fn(() => {
    throw new Error("notFound");
  }),
}));

vi.mock("@/lib/queries", () => ({
  getRunDetail: vi.fn(),
  getRunReports: vi.fn(),
}));

import { getRunDetail, getRunReports } from "@/lib/queries";

describe("ReportsPage", () => {
  it("renders reports and proposed decisions", async () => {
    vi.mocked(getRunDetail).mockResolvedValue({
      id: "run-1",
      title: "Phase 03 Reports Smoke",
    } as never);
    vi.mocked(getRunReports).mockResolvedValue({
      agentSessions: [
        {
          id: "as-1",
          outputPayload: { overall_signal: "risk" },
          outputContract: "REVIEW_REPORT",
          validationStatus: "VALID",
          validationErrors: [],
          createdAt: new Date("2026-07-01T10:00:00Z"),
          agent: { role: "review_supervisor" },
        },
      ],
      workSessions: [
        {
          id: "ws-1",
          rollupReport: { synthesis: "Product rollup" },
          createdAt: new Date("2026-07-01T10:01:00Z"),
          ownerAgent: { role: "product_supervisor" },
        },
      ],
      decisions: [
        {
          id: "decision-1",
          title: "Ship a focused study MVP",
          decisionType: "PRODUCT",
          status: "PROPOSED",
          sourceAgentSessionId: "as-1",
          sourceWorkSessionId: "ws-1",
          rationale: "Keep the MVP narrow.",
          payload: { impacted_goals: ["goal-1"] },
          ownerAgent: { role: "product_supervisor" },
        },
      ],
    } as never);

    const { default: ReportsPage } = await import("@/app/runs/[runId]/reports/page");
    render(await ReportsPage({ params: Promise.resolve({ runId: "run-1" }) }));

    expect(screen.getByRole("heading", { name: "Phase 03 Reports Smoke" })).toBeInTheDocument();
    expect(screen.getByText("Decision Packets")).toBeInTheDocument();
    expect(screen.getByText(/product_supervisor · Ship a focused study MVP/)).toBeInTheDocument();
    expect(screen.getAllByText("Validation errors").length).toBeGreaterThan(0);
  });
});
