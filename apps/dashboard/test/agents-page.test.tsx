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
  getRunAgents: vi.fn(),
}));

import { getRunAgents, getRunDetail } from "@/lib/queries";

describe("AgentsPage", () => {
  it("renders active agents and their sessions", async () => {
    vi.mocked(getRunDetail).mockResolvedValue({
      id: "run-1",
      title: "Phase 03 Domain Agents Smoke",
    } as never);
    vi.mocked(getRunAgents).mockResolvedValue([
      {
        id: "agent-1",
        slug: "product_supervisor",
        label: "Product Supervisor",
        role: "product_supervisor",
        isActive: true,
        config: { output_contract: "supervisor_rollup_report" },
        sessions: [
          {
            id: "session-1",
            status: "COMPLETED",
            outputContract: "SUPERVISOR_ROLLUP_REPORT",
            validationStatus: "VALID",
            workSessionId: "work-session-1",
            modelCalls: [{ inputTokens: 100, outputTokens: 80 }],
          },
        ],
      },
    ] as never);

    const { default: AgentsPage } = await import("@/app/runs/[runId]/agents/page");
    render(await AgentsPage({ params: Promise.resolve({ runId: "run-1" }) }));

    expect(screen.getByRole("heading", { name: "Phase 03 Domain Agents Smoke" })).toBeInTheDocument();
    expect(screen.getByText("Product Supervisor")).toBeInTheDocument();
    expect(screen.getByText(/1 session\(s\)/)).toBeInTheDocument();
    expect(screen.getByText("Config")).toBeInTheDocument();
  });
});
