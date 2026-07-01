import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimelineFeed } from "@/components/timeline/timeline-feed";

describe("TimelineFeed", () => {
  it("renders events, triggers, actions and decisions together", () => {
    render(
      <TimelineFeed
        events={[
          {
            id: "event-1",
            runId: "run-1",
            sourceType: "graph",
            sourceId: "run-1",
            eventType: "CONTROL_LOOP_COMPLETED",
            summary: "Run completed",
            payload: {},
            createdAt: new Date("2026-07-01T10:00:00Z"),
          },
        ] as never}
        triggers={[
          {
            id: "trigger-1",
            runId: "run-1",
            sourceEventId: null,
            triggerType: "GOAL_BLOCKED",
            sourceType: "goal",
            sourceId: "goal-1",
            dedupeKey: "goal-1",
            status: "RESOLVED",
            reason: "Goal blocked",
            payload: {},
            createdAt: new Date("2026-07-01T10:01:00Z"),
            resolvedAt: new Date("2026-07-01T10:01:30Z"),
          },
        ] as never}
        workflowActions={[
          {
            id: "action-1",
            runId: "run-1",
            triggerId: "trigger-1",
            dedupeKey: "action-1",
            actionType: "WORK_SESSION",
            requestedBy: "control_plane",
            assignedTo: "project_director",
            status: "COMPLETED",
            reason: "Work session created",
            inputPayload: {},
            outputPayload: {},
            startedAt: new Date("2026-07-01T10:02:00Z"),
            endedAt: new Date("2026-07-01T10:03:00Z"),
            createdAt: new Date("2026-07-01T10:02:00Z"),
          },
        ] as never}
        decisions={[
          {
            id: "decision-1",
            runId: "run-1",
            workflowActionId: "action-1",
            goalId: "goal-1",
            title: "Decision",
            description: "Description",
            status: "PROPOSED",
            decisionType: "WORKFLOW",
            ownerAgentId: "agent-1",
            rationale: "Rationale",
            alternativesConsidered: [],
            payload: {},
            supersedesDecisionId: null,
            createdAt: new Date("2026-07-01T10:04:00Z"),
            validatedAt: null,
          },
        ] as never}
      />,
    );

    expect(screen.getByText("Run completed")).toBeInTheDocument();
    expect(screen.getByText("Goal blocked")).toBeInTheDocument();
    expect(screen.getByText("Work session created")).toBeInTheDocument();
    expect(screen.getByText("Decision")).toBeInTheDocument();
  });
});
