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
  getRunDiscussions: vi.fn(),
}));

import { getRunDetail, getRunDiscussions } from "@/lib/queries";

describe("DiscussionsPage", () => {
  it("renders bounded discussion rounds and linked decisions", async () => {
    vi.mocked(getRunDetail).mockResolvedValue({
      id: "run-1",
      title: "Phase 05 Discussion Smoke",
    } as never);
    vi.mocked(getRunDiscussions).mockResolvedValue([
      {
        id: "discussion-1",
        title: "Resolve product/tech contradiction",
        objective: "Align the scope with the technical architecture.",
        status: "completed",
        participants: [
          { role: "product_supervisor" },
          { role: "cto_supervisor" },
          { role: "review_supervisor" },
        ],
        budgetTokens: 2000,
        maxRounds: 4,
        roundsCompleted: 2,
        summary: {
          agreements: ["Keep the scope small"],
          arbitration_required: true,
        },
        decisionOutput: {
          decisions_recommended: ["Validate narrow scope"],
        },
        sourceRefs: [],
        dedupeKey: "discussion-dedupe",
        startedAt: new Date("2026-07-02T10:00:00Z"),
        endedAt: new Date("2026-07-02T10:10:00Z"),
        createdAt: new Date("2026-07-02T10:00:00Z"),
        goalId: "goal-1",
        triggerId: "trigger-1",
        workflowActionId: "action-discussion",
        goal: {
          title: "Review MVP scope",
          status: "NEEDS_ARBITRATION",
        },
        rounds: [
          {
            id: "round-1",
            roundNumber: 1,
            roundType: "position",
            status: "completed",
            facilitatorRole: "project_director",
            payload: { prompt: "position" },
            messages: [{ role: "product_supervisor", content: "Keep MVP narrow." }],
            summary: "Participants stated positions.",
            sourceAgentSessionIds: [],
            sourceModelCallIds: [],
            sourceRefs: [],
            startedAt: new Date("2026-07-02T10:01:00Z"),
            completedAt: new Date("2026-07-02T10:02:00Z"),
            createdAt: new Date("2026-07-02T10:01:00Z"),
          },
        ],
        decisions: [
          {
            id: "decision-1",
            title: "Narrow scope",
            status: "VALIDATED",
            rationale: "Lower delivery risk.",
          },
        ],
      },
    ] as never);

    const { default: DiscussionsPage } = await import("@/app/runs/[runId]/discussions/page");
    render(await DiscussionsPage({ params: Promise.resolve({ runId: "run-1" }) }));

    expect(screen.getByRole("heading", { name: "Phase 05 Discussion Smoke" })).toBeInTheDocument();
    expect(screen.getByText("Resolve product/tech contradiction")).toBeInTheDocument();
    expect(screen.getByText("Participants stated positions.")).toBeInTheDocument();
    expect(screen.getByText("product supervisor")).toBeInTheDocument();
    expect(screen.getByText("Decision output")).toBeInTheDocument();
  });
});
