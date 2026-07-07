import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("@/lib/queries", () => ({
  getRunSandboxes: vi.fn(),
}));

import { getRunSandboxes } from "@/lib/queries";

describe("SandboxesPage", () => {
  it("renders sandbox cockpit panels", async () => {
    vi.mocked(getRunSandboxes).mockResolvedValue({
      run: {
        id: "run-1",
        title: "Phase 08 Sandbox Smoke",
      },
      sandboxes: [
        {
          id: "sandbox-1",
          status: "COMPLETED",
          provider: "local",
          startedAt: new Date("2026-07-06T10:00:00Z"),
          capabilities: ["write_workspace", "read_artifacts", "run_tests"],
          workspacePath: ".charlotte/sandboxes/sandbox-1/workspace",
          artifactsPath: ".charlotte/sandboxes/sandbox-1/artifacts",
          snapshotPath: ".charlotte/sandboxes/sandbox-1/snapshots/workspace.tar.gz",
          statusReason: null,
          commands: [
            {
              id: "command-1",
              status: "COMPLETED",
              command: "python3 prototype_task.py",
              durationMs: 12,
              stdoutPreview: "prototype-ok",
              stderrPreview: "",
              filesChanged: ["prototype_task.py"],
              artifactsCreated: ["result.txt"],
            },
          ],
          artifacts: [
            {
              id: "artifact-1",
              relativePath: "result.txt",
            },
          ],
          toolCalls: [
            {
              id: "tool-1",
            },
          ],
        },
      ],
      toolCalls: [
        {
          id: "tool-1",
          status: "COMPLETED",
          toolName: "prototype.run",
          durationMs: 15,
          inputSummary: "keys=objective",
          outputSummary: "prototype task completed",
          errorSummary: null,
        },
      ],
      grants: [
        {
          id: "grant-1",
          status: "GRANTED",
          preset: "prototype",
          requestedCapabilities: ["write_workspace", "read_artifacts", "run_tests"],
          grantedCapabilities: ["write_workspace", "read_artifacts", "run_tests"],
          deniedCapabilities: [],
        },
      ],
      repoTasks: [
        {
          id: "repo-task-1",
          status: "completed",
          targetType: "local_repo",
          targetRef: "apps/orchestrator",
          reportPayload: { summary: "repo explored" },
        },
      ],
    } as never);

    const { default: SandboxesPage } = await import("@/app/runs/[runId]/sandboxes/page");
    render(await SandboxesPage({ params: Promise.resolve({ runId: "run-1" }) }));

    expect(screen.getByRole("heading", { name: "Sandbox Cockpit" })).toBeInTheDocument();
    expect(screen.getByText("Phase 08 Sandbox Smoke")).toBeInTheDocument();
    expect(screen.getByText("python3 prototype_task.py")).toBeInTheDocument();
    expect(screen.getByText("Capability Grants")).toBeInTheDocument();
    expect(screen.getAllByText("Repo Tasks").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Tool Calls").length).toBeGreaterThan(0);
    expect(screen.getByText("prototype.run")).toBeInTheDocument();
  });
});
