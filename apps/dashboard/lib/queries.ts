import { Prisma } from "@prisma/client";

import { prisma } from "@/lib/prisma";

export async function listRuns() {
  return prisma.run.findMany({
    orderBy: {
      createdAt: "desc",
    },
    include: {
      modelCalls: {
        select: {
          inputTokens: true,
          outputTokens: true,
        },
      },
    },
  });
}

export async function getRunAgents(runId: string) {
  return prisma.agent.findMany({
    where: {
      isActive: true,
    },
    orderBy: {
      slug: "asc",
    },
    include: {
      sessions: {
        where: {
          runId,
        },
        orderBy: {
          createdAt: "asc",
        },
        include: {
          modelCalls: true,
        },
      },
    },
  });
}

export async function getRunAgentSessions(runId: string) {
  return prisma.agentSession.findMany({
    where: {
      runId,
    },
    orderBy: {
      createdAt: "asc",
    },
    include: {
      agent: true,
      modelCalls: true,
    },
  });
}

export async function getRunReports(runId: string) {
  const [agentSessions, workSessions, decisions] = await Promise.all([
    prisma.agentSession.findMany({
      where: {
        runId,
      },
      orderBy: {
        createdAt: "asc",
      },
      include: {
        agent: true,
      },
    }),
    prisma.workSession.findMany({
      where: {
        runId,
      },
      orderBy: {
        createdAt: "asc",
      },
      include: {
        ownerAgent: true,
      },
    }),
    prisma.decision.findMany({
      where: {
        runId,
      },
      orderBy: {
        createdAt: "asc",
      },
      include: {
        ownerAgent: true,
      },
    }),
  ]);

  return {
    agentSessions,
    workSessions,
    decisions,
  };
}

export async function getRunReviews(runId: string) {
  const sessions = await prisma.agentSession.findMany({
    where: {
      runId,
      OR: [
        {
          outputContract: {
            in: ["review_report", "REVIEW_REPORT"],
          },
        },
        {
          reviewKind: {
            not: null,
          },
        },
        {
          qualitySignal: {
            not: null,
          },
        },
      ],
    },
    orderBy: {
      createdAt: "asc",
    },
    include: {
      agent: true,
      workflowAction: true,
      contextPack: true,
      reviewedArtifact: true,
      reviewedArtifactVersion: true,
      modelCalls: {
        orderBy: {
          createdAt: "asc",
        },
      },
      proposedDecisions: {
        orderBy: {
          createdAt: "asc",
        },
      },
    },
  });

  return sessions.filter((session) => {
    const contract = session.outputContract?.toLowerCase();
    return (
      contract === "review_report" ||
      Boolean(session.reviewKind) ||
      Boolean(session.qualitySignal)
    );
  });
}

export async function getRunArbitrations(runId: string) {
  const sessions = await prisma.agentSession.findMany({
    where: {
      runId,
      OR: [
        {
          outputContract: {
            in: ["arbitration_result", "ARBITRATION_RESULT"],
          },
        },
        {
          arbitratedDecisions: {
            some: {},
          },
        },
      ],
    },
    orderBy: {
      createdAt: "asc",
    },
    include: {
      agent: true,
      workflowAction: true,
      contextPack: true,
      modelCalls: {
        orderBy: {
          createdAt: "asc",
        },
      },
      arbitratedDecisions: {
        orderBy: {
          createdAt: "asc",
        },
      },
    },
  });

  return sessions.filter((session) => {
    const contract = session.outputContract?.toLowerCase();
    return contract === "arbitration_result" || session.arbitratedDecisions.length > 0;
  });
}

export async function getRunDiscussions(runId: string) {
  return prisma.discussion.findMany({
    where: {
      runId,
    },
    orderBy: {
      createdAt: "asc",
    },
    include: {
      goal: true,
      trigger: true,
      workflowAction: true,
      rounds: {
        orderBy: {
          roundNumber: "asc",
        },
      },
      decisions: {
        orderBy: {
          createdAt: "asc",
        },
      },
    },
  });
}

export async function getRunArtifactRevisions(runId: string) {
  return prisma.artifactVersion.findMany({
    where: {
      artifact: {
        runId,
      },
      OR: [
        {
          revisedFromVersionId: {
            not: null,
          },
        },
        {
          revisionReason: {
            not: null,
          },
        },
        {
          revisionRequest: {
            not: Prisma.DbNull,
          },
        },
      ],
    },
    orderBy: {
      createdAt: "asc",
    },
    include: {
      artifact: true,
      revisedFromVersion: true,
      sourceWorkflowAction: true,
      sourceAgentSession: {
        include: {
          agent: true,
        },
      },
    },
  });
}

export async function getRunArtifacts(runId: string) {
  return prisma.artifact.findMany({
    where: {
      runId,
    },
    orderBy: {
      createdAt: "asc",
    },
    include: {
      ownerAgent: true,
      goal: true,
      workflowAction: true,
      currentVersion: true,
      versions: {
        orderBy: {
          versionNumber: "asc",
        },
        include: {
          revisedFromVersion: true,
          revisedVersions: true,
          reviewSessions: {
            orderBy: {
              createdAt: "asc",
            },
            include: {
              agent: true,
              modelCalls: true,
            },
          },
        },
      },
    },
  });
}

export async function getRunDetail(runId: string) {
  return prisma.run.findUnique({
    where: {
      id: runId,
    },
    include: {
      goals: {
        orderBy: {
          createdAt: "asc",
        },
      },
      events: {
        orderBy: {
          createdAt: "asc",
        },
      },
      contextPacks: {
        orderBy: {
          createdAt: "asc",
        },
      },
      modelCalls: {
        orderBy: {
          createdAt: "asc",
        },
      },
      agentSessions: {
        orderBy: {
          createdAt: "asc",
        },
        include: {
          agent: true,
          modelCalls: {
            orderBy: {
              createdAt: "asc",
            },
          },
        },
      },
      sandboxSessions: {
        orderBy: {
          startedAt: "asc",
        },
        include: {
          commands: {
            orderBy: {
              createdAt: "asc",
            },
          },
          artifacts: {
            orderBy: {
              createdAt: "asc",
            },
          },
          toolCalls: {
            orderBy: {
              createdAt: "asc",
            },
          },
        },
      },
      sandboxArtifacts: {
        orderBy: {
          createdAt: "asc",
        },
      },
      capabilityGrants: {
        orderBy: {
          createdAt: "asc",
        },
      },
      repoTasks: {
        orderBy: {
          createdAt: "asc",
        },
      },
      triggers: {
        orderBy: {
          createdAt: "asc",
        },
      },
      workflowActions: {
        orderBy: {
          createdAt: "asc",
        },
      },
      workSessions: {
        orderBy: {
          createdAt: "asc",
        },
        include: {
          ownerAgent: true,
        },
      },
      decisions: {
        orderBy: {
          createdAt: "asc",
        },
        include: {
          ownerAgent: true,
        },
      },
      artifacts: {
        orderBy: {
          createdAt: "asc",
        },
        include: {
          ownerAgent: true,
          currentVersion: true,
          versions: {
            orderBy: {
              versionNumber: "asc",
            },
            include: {
              reviewSessions: {
                orderBy: {
                  createdAt: "asc",
                },
              },
              revisedVersions: true,
            },
          },
        },
      },
      discussions: {
        orderBy: {
          createdAt: "asc",
        },
        include: {
          rounds: {
            orderBy: {
              roundNumber: "asc",
            },
          },
          decisions: {
            orderBy: {
              createdAt: "asc",
            },
          },
        },
      },
      roleSnapshots: {
        orderBy: {
          createdAt: "asc",
        },
      },
      toolCalls: {
        orderBy: {
          createdAt: "asc",
        },
      },
      knowledgeAtoms: {
        orderBy: {
          createdAt: "asc",
        },
      },
      secondBrainUpdates: {
        orderBy: {
          createdAt: "asc",
        },
      },
    },
  });
}

export async function getRunSandboxes(runId: string) {
  const [run, sandboxes, toolCalls, grants, repoTasks] = await Promise.all([
    prisma.run.findUnique({
      where: {
        id: runId,
      },
    }),
    prisma.sandboxSession.findMany({
      where: {
        runId,
      },
      orderBy: {
        startedAt: "asc",
      },
      include: {
        commands: {
          orderBy: {
            createdAt: "asc",
          },
        },
        artifacts: {
          orderBy: {
            createdAt: "asc",
          },
        },
        toolCalls: {
          orderBy: {
            createdAt: "asc",
          },
        },
      },
    }),
    prisma.toolCall.findMany({
      where: {
        runId,
      },
      orderBy: {
        createdAt: "asc",
      },
    }),
    prisma.capabilityGrant.findMany({
      where: {
        runId,
      },
      orderBy: {
        createdAt: "asc",
      },
    }),
    prisma.repoTask.findMany({
      where: {
        runId,
      },
      orderBy: {
        createdAt: "asc",
      },
    }),
  ]);

  return {
    run,
    sandboxes,
    toolCalls,
    grants,
    repoTasks,
  };
}
