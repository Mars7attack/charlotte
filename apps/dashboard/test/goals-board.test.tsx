import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { GoalsBoard } from "@/components/goals/goals-board";

describe("GoalsBoard", () => {
  it("renders parent and child goals without crashing", () => {
    render(
      <GoalsBoard
        goals={[
          {
            id: "goal-1",
            runId: "run-1",
            parentGoalId: null,
            title: "Global goal",
            description: "Global goal description",
            status: "IN_PROGRESS",
            priority: "REQUIRED",
            ownerAgentId: "agent-1",
            participants: [],
            validationCriteria: {},
            blockers: [],
            createdBy: "test",
            createdAt: new Date(),
            updatedAt: new Date(),
            validatedAt: null,
          },
          {
            id: "goal-2",
            runId: "run-1",
            parentGoalId: "goal-1",
            title: "Child goal",
            description: "Child goal description",
            status: "NEEDS_REVIEW",
            priority: "RECOMMENDED",
            ownerAgentId: "agent-1",
            participants: [],
            validationCriteria: { ready: true },
            blockers: [],
            createdBy: "test",
            createdAt: new Date(),
            updatedAt: new Date(),
            validatedAt: null,
          },
        ] as never}
      />,
    );

    expect(screen.getByText("Global goal")).toBeInTheDocument();
    expect(screen.getByText("Child goal")).toBeInTheDocument();
    expect(screen.getByText(/parent: Global goal/)).toBeInTheDocument();
  });
});
