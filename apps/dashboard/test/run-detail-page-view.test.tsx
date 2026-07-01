import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { RunDetailPageView } from "@/app/runs/[runId]/run-detail-page-view";

describe("RunDetailPageView", () => {
  it("renders overview, timeline and failure details", () => {
    render(
      <RunDetailPageView
        run={
          {
            id: "run-1",
            title: "Smoke Charlotte",
            initialPrompt: "Creer un mini-SaaS.",
            mode: "lab",
            status: "FAILED",
            globalGoal: "Bootstrap observable run",
            config: {},
            startedAt: new Date("2026-07-01T10:00:00Z"),
            endedAt: new Date("2026-07-01T10:02:00Z"),
            budgetTokens: null,
            budgetCost: null,
            budgetTimeSeconds: null,
            finalSummary: null,
            stopReason: "openrouter_error",
            createdAt: new Date("2026-07-01T10:00:00Z"),
            updatedAt: new Date("2026-07-01T10:02:00Z"),
            goals: [
              {
                id: "goal-1",
                runId: "run-1",
                parentGoalId: null,
                title: "Goal",
                description: "Goal",
                status: "BLOCKED",
                priority: "HIGH",
                ownerAgentId: null,
                participants: [],
                validationCriteria: {},
                blockers: [],
                createdBy: "api",
                createdAt: new Date(),
                updatedAt: new Date(),
                validatedAt: null,
              },
            ],
            events: [
              {
                id: "event-1",
                runId: "run-1",
                sourceType: "graph",
                sourceId: "run-1",
                eventType: "RUN_FAILED",
                summary: "Run failed",
                payload: { reason: "openrouter_error" },
                createdAt: new Date(),
              },
            ],
            contextPacks: [
              {
                id: "cp-1",
                runId: "run-1",
                agentId: null,
                goalId: "goal-1",
                contextType: "TASK",
                inputSources: ["global_goal"],
                content: "Context",
                tokenEstimate: 42,
                createdBy: "context_broker",
                createdAt: new Date(),
              },
            ],
            modelCalls: [
              {
                id: "mc-1",
                runId: "run-1",
                agentSessionId: "as-1",
                provider: "openrouter",
                model: "openai/gpt-4.1-mini",
                inputTokens: 80,
                outputTokens: null,
                costEstimate: null,
                latencyMs: 1200,
                params: { error: { message: "boom" } },
                status: "FAILED",
                responseText: null,
                createdAt: new Date(),
              },
            ],
            sandboxSessions: [
              {
                id: "ss-1",
                runId: "run-1",
                agentSessionId: "as-1",
                provider: "local",
                status: "COMPLETED",
                capabilities: ["run_shell"],
                config: {},
                startedAt: new Date(),
                endedAt: new Date(),
                commands: [
                  {
                    id: "cmd-1",
                    sandboxSessionId: "ss-1",
                    command: "python3 -c print('charlotte-sandbox-smoke')",
                    status: "COMPLETED",
                    exitCode: 0,
                    stdoutPreview: "charlotte-sandbox-smoke",
                    stderrPreview: "",
                    filesChanged: [],
                    artifactsCreated: [],
                    durationMs: 10,
                    createdAt: new Date(),
                  },
                ],
              },
            ],
            capabilityGrants: [
              {
                id: "grant-1",
                runId: "run-1",
                agentSessionId: "as-1",
                workflowActionId: null,
                requestedCapabilities: ["run_shell"],
                grantedCapabilities: ["run_shell"],
                deniedCapabilities: [],
                reason: "allowlist",
                status: "GRANTED",
                createdAt: new Date(),
              },
            ],
            knowledgeAtoms: [
              {
                id: "atom-1",
                runId: "run-1",
                sourceType: "run",
                sourceId: "run-1",
                atomType: "RUN",
                title: "RUN Smoke Charlotte",
                summary: "Summary",
                status: "CANDIDATE",
                tags: ["phase-01"],
                payload: { summary: "Summary" },
                createdByAgentId: null,
                createdAt: new Date(),
              },
            ],
            secondBrainUpdates: [
              {
                id: "sb-1",
                runId: "run-1",
                status: "CREATED",
                inputAtoms: ["atom-1"],
                createdNotes: ["handoffs/run.md"],
                updatedNotes: [],
                skippedDuplicates: [],
                warnings: [],
                createdAt: new Date(),
              },
            ],
          } as never
        }
      />,
    );

    expect(screen.getByText("Timeline")).toBeInTheDocument();
    expect(screen.getByText("Model Calls")).toBeInTheDocument();
    expect(screen.getByText(/Error visible: yes/)).toBeInTheDocument();
    expect(screen.getByText("Memory Smoke")).toBeInTheDocument();
  });
});
