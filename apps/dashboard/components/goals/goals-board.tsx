import { Goal } from "@prisma/client";

import { JsonPanel } from "@/components/json-panel";
import { StatusPill } from "@/components/status-pill";
import { formatDateTime } from "@/lib/format";

type GoalsBoardProps = {
  goals: Goal[];
};

export function GoalsBoard({ goals }: GoalsBoardProps) {
  const goalMap = new Map(goals.map((goal) => [goal.id, goal]));
  const orderedGoals = [...goals].sort((left, right) => {
    if (left.parentGoalId === right.id) {
      return 1;
    }
    if (right.parentGoalId === left.id) {
      return -1;
    }
    return left.createdAt.getTime() - right.createdAt.getTime();
  });

  return (
    <div className="space-y-4">
      {orderedGoals.map((goal) => {
        const parent = goal.parentGoalId ? goalMap.get(goal.parentGoalId) : null;
        return (
          <article
            key={goal.id}
            className="rounded-[26px] border border-white/10 bg-white/5 p-5 shadow-[0_18px_60px_-38px_rgba(2,8,20,0.95)]"
          >
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  <StatusPill label={goal.status} />
                  <StatusPill label={goal.priority} />
                  {parent ? (
                    <span className="text-xs uppercase tracking-[0.22em] text-slate-400">
                      parent: {parent.title}
                    </span>
                  ) : (
                    <span className="text-xs uppercase tracking-[0.22em] text-slate-400">
                      goal global
                    </span>
                  )}
                </div>
                <div>
                  <h3 className="text-lg font-semibold text-white">{goal.title}</h3>
                  <p className="mt-2 max-w-3xl text-sm leading-7 text-slate-200">
                    {goal.description}
                  </p>
                </div>
              </div>
              <div className="text-right text-sm text-slate-300">
                <div>{formatDateTime(goal.createdAt)}</div>
                <div className="mt-2">Updated {formatDateTime(goal.updatedAt)}</div>
              </div>
            </div>

            <div className="mt-5 grid gap-4 lg:grid-cols-2">
              <JsonPanel title="Blockers" value={goal.blockers} />
              <JsonPanel title="Validation Criteria" value={goal.validationCriteria} />
            </div>
          </article>
        );
      })}
    </div>
  );
}
