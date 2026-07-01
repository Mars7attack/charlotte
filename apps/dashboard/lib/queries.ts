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
      },
      decisions: {
        orderBy: {
          createdAt: "asc",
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
