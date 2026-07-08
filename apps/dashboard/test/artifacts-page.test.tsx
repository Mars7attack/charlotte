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
  getRunArtifacts: vi.fn(),
}));

import { getRunArtifacts, getRunDetail } from "@/lib/queries";

describe("ArtifactsPage", () => {
  it("renders artifact versions and sources", async () => {
    vi.mocked(getRunDetail).mockResolvedValue({
      id: "run-1",
      title: "Phase 04 Artifact Smoke",
    } as never);
    vi.mocked(getRunArtifacts).mockResolvedValue([
      {
        id: "artifact-1",
        artifactKey: "01_project_brief",
        artifactType: "PROJECT_BRIEF",
        status: "REVIEWED",
        name: "01 Project Brief",
        goalId: "goal-1",
        workflowActionId: "action-1",
        ownerAgent: { role: "project_director" },
        createdAt: new Date("2026-07-02T10:00:00Z"),
        currentVersion: {
          id: "artifact-version-1",
          versionNumber: 1,
        },
        versions: [
          {
            id: "artifact-version-1",
            versionNumber: 1,
            title: "01 Project Brief",
            content: "# 01 Project Brief\n\nSummary line.\n\n## Sources\n\n- work_session:ws-1\n",
            contentFormat: "MARKDOWN",
            summary: "Summary line.",
            sourceRefs: [
              {
                source_id: "ws-1",
                source_type: "work_session",
                output_contract: "supervisor_rollup_report",
                validation_status: "valid",
                content_hash: "abcdef1234567890",
                label: "Product Supervisor Rollup",
              },
            ],
            validationStatus: "VALID",
            validationErrors: [],
            structuredPayload: { artifact_type: "project_brief" },
            createdAt: new Date("2026-07-02T10:01:00Z"),
          },
        ],
      },
    ] as never);

    const { default: ArtifactsPage } = await import("@/app/runs/[runId]/artifacts/page");
    render(await ArtifactsPage({ params: Promise.resolve({ runId: "run-1" }) }));

    expect(screen.getByRole("heading", { name: "Phase 04 Artifact Smoke" })).toBeInTheDocument();
    expect(screen.getAllByText("01 Project Brief").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Sources").length).toBeGreaterThan(0);
    expect(screen.getByText(/Product Supervisor Rollup/)).toBeInTheDocument();
    expect(screen.getByText("Final report")).toBeInTheDocument();
  });
});
