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
  getRunReviews: vi.fn(),
  getRunArbitrations: vi.fn(),
}));

import { getRunArbitrations, getRunDetail, getRunReviews } from "@/lib/queries";

describe("ReviewsPage", () => {
  it("renders review quality signals and arbitration payloads", async () => {
    vi.mocked(getRunDetail).mockResolvedValue({
      id: "run-1",
      title: "Phase 05 Quality Smoke",
    } as never);
    vi.mocked(getRunReviews).mockResolvedValue([
      {
        id: "review-1",
        outputContract: "review_report",
        reviewKind: "artifact_quality",
        qualitySignal: "needs_revision",
        summary: "The artifact needs another pass.",
        outputPayload: {
          contradictions: [{ severity: "medium" }],
          risks: [{ title: "Traceability gap" }],
          artifact_revision_requests: [{ artifact_key: "01_project_brief" }],
        },
        validationStatus: "VALID",
        validationErrors: [],
        createdAt: new Date("2026-07-02T10:00:00Z"),
        workflowActionId: "action-review",
        reviewedArtifactId: "artifact-1",
        reviewedArtifactVersionId: "artifact-version-1",
        reviewedArtifact: {
          name: "01 Project Brief",
          artifactKey: "01_project_brief",
        },
        reviewedArtifactVersion: {
          versionNumber: 1,
          title: "01 Project Brief",
        },
        agent: {
          role: "review_supervisor",
          label: "Review Supervisor",
        },
        modelCalls: [
          {
            id: "model-call-1",
            inputTokens: 100,
            outputTokens: 40,
            status: "COMPLETED",
          },
        ],
        proposedDecisions: [],
      },
    ] as never);
    vi.mocked(getRunArbitrations).mockResolvedValue([
      {
        id: "arbitration-1",
        outputContract: "arbitration_result",
        summary: "Project Director selected the safer scope.",
        outputPayload: { selected_option: "narrow_scope" },
        validationStatus: "VALID",
        createdAt: new Date("2026-07-02T10:05:00Z"),
        workflowActionId: "action-arbitration",
        agent: {
          role: "project_director",
          label: "Project Director",
        },
        modelCalls: [],
        arbitratedDecisions: [
          {
            id: "decision-1",
            title: "Scope arbitration",
            status: "VALIDATED",
            rationale: "Lower risk.",
          },
        ],
      },
    ] as never);

    const { default: ReviewsPage } = await import("@/app/runs/[runId]/reviews/page");
    render(await ReviewsPage({ params: Promise.resolve({ runId: "run-1" }) }));

    expect(screen.getByRole("heading", { name: "Phase 05 Quality Smoke" })).toBeInTheDocument();
    expect(screen.getByText("Reviews & Arbitration")).toBeInTheDocument();
    expect(screen.getByText("01 Project Brief")).toBeInTheDocument();
    expect(screen.getAllByText("needs revision").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Arbitrations").length).toBeGreaterThan(0);
  });
});
