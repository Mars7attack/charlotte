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
}));

import { getRunDetail } from "@/lib/queries";

describe("SessionsPage", () => {
  it("renders work sessions and related agent sessions", async () => {
    vi.mocked(getRunDetail).mockResolvedValue({
      id: "run-1",
      title: "Phase 03 Sessions Smoke",
      workSessions: [
        {
          id: "ws-1",
          sessionType: "product_discovery_scope",
          status: "COMPLETED",
          createdAt: new Date("2026-07-01T10:00:00Z"),
          title: "Product discovery session",
          domain: "product",
          goalId: "goal-1",
          workflowActionId: "action-1",
          inputContextPackId: "cp-1",
          summary: "Structured product rollup",
          rollupReport: { synthesis: "Structured product rollup" },
        },
      ],
      agentSessions: [
        {
          id: "as-1",
          workSessionId: "ws-1",
          outputContract: "SUPERVISOR_ROLLUP_REPORT",
          validationStatus: "VALID",
          agent: { role: "product_supervisor" },
          modelCalls: [{ id: "mc-1" }],
        },
      ],
    } as never);

    const { default: SessionsPage } = await import("@/app/runs/[runId]/sessions/page");
    render(await SessionsPage({ params: Promise.resolve({ runId: "run-1" }) }));

    expect(screen.getByRole("heading", { name: "Phase 03 Sessions Smoke" })).toBeInTheDocument();
    expect(screen.getByText("Product discovery session")).toBeInTheDocument();
    expect(screen.getByText("Agent Sessions")).toBeInTheDocument();
    expect(screen.getByText(/Domaine: product/)).toBeInTheDocument();
  });
});
