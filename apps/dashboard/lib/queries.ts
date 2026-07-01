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
        },
      },
      capabilityGrants: {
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
