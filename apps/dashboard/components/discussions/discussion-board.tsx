import Link from "next/link";

import { JsonPanel } from "@/components/json-panel";
import { MetricCard } from "@/components/metric-card";
import { StatusPill } from "@/components/status-pill";
import { formatDateTime, formatInteger } from "@/lib/format";

type DiscussionBoardItem = {
  id: string;
  title: string;
  objective: string;
  status: string;
  participants: unknown;
  budgetTokens: number | null;
  maxRounds: number;
  roundsCompleted: number;
  summary: unknown;
  decisionOutput: unknown;
  sourceRefs: unknown;
  dedupeKey: string | null;
  startedAt: Date | null;
  endedAt: Date | null;
  createdAt: Date;
  goalId: string | null;
  triggerId: string | null;
  workflowActionId: string | null;
  goal?: {
    title: string;
    status: string;
  } | null;
  rounds: Array<{
    id: string;
    roundNumber: number;
    roundType: string;
    status: string;
    facilitatorRole: string | null;
    payload: unknown;
    messages: unknown;
    summary: string | null;
    sourceAgentSessionIds: unknown;
    sourceModelCallIds: unknown;
    sourceRefs: unknown;
    startedAt: Date | null;
    completedAt: Date | null;
    createdAt: Date;
  }>;
  decisions: Array<{
    id: string;
    title: string;
    status: string;
    rationale: string;
  }>;
};

type DiscussionBoardProps = {
  runId: string;
  discussions: DiscussionBoardItem[];
};

function participantLabels(value: unknown): string[] {
  if (!Array.isArray(value)) {
    return [];
  }

  return value.flatMap((entry) => {
    if (typeof entry === "string") {
      return [entry];
    }
    if (entry && typeof entry === "object" && !Array.isArray(entry)) {
      const record = entry as Record<string, unknown>;
      const role = record.role ?? record.agent_role ?? record.slug ?? record.label;
      return typeof role === "string" ? [role] : [];
    }
    return [];
  });
}

export function DiscussionBoard({ runId, discussions }: DiscussionBoardProps) {
  const roundCount = discussions.reduce(
    (total, discussion) => total + discussion.rounds.length,
    0,
  );
  const arbitrationRequired = discussions.filter((discussion) => {
    if (!discussion.summary || typeof discussion.summary !== "object" || Array.isArray(discussion.summary)) {
      return false;
    }
    const summary = discussion.summary as Record<string, unknown>;
    return summary.arbitration_required === true;
  }).length;

  return (
    <div className="space-y-8">
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Discussions" value={formatInteger(discussions.length)} />
        <MetricCard label="Rounds" value={formatInteger(roundCount)} />
        <MetricCard label="Arbitration Required" value={formatInteger(arbitrationRequired)} />
        <MetricCard
          label="Decisions Linked"
          value={formatInteger(
            discussions.reduce((total, discussion) => total + discussion.decisions.length, 0),
          )}
        />
      </section>

      <section className="space-y-5">
        {discussions.length === 0 ? (
          <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6">
            <p className="text-sm text-slate-300">
              Aucune discussion Phase 05 n&apos;est encore rattachee a ce run.
            </p>
          </article>
        ) : null}

        {discussions.map((discussion) => {
          const participants = participantLabels(discussion.participants);

          return (
            <article
              key={discussion.id}
              className="rounded-[30px] border border-lime-300/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]"
            >
              <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center gap-3">
                    <StatusPill label={discussion.status} />
                    <StatusPill label={`${discussion.roundsCompleted}/${discussion.maxRounds} rounds`} />
                    {discussion.goal ? <StatusPill label={discussion.goal.status} /> : null}
                    <span className="text-sm text-slate-300">
                      {formatDateTime(discussion.createdAt)}
                    </span>
                  </div>
                  <div>
                    <h2 className="text-xl font-semibold text-white">{discussion.title}</h2>
                    <p className="mt-1 max-w-3xl text-sm leading-7 text-slate-300">
                      {discussion.objective}
                    </p>
                  </div>
                </div>
                <div className="rounded-[24px] border border-white/10 bg-white/5 px-5 py-4 text-sm text-slate-300">
                  <div>Budget: {formatInteger(discussion.budgetTokens)} tokens</div>
                  <div>Goal: {discussion.goal?.title ?? discussion.goalId ?? "n/a"}</div>
                  <div>Action: {discussion.workflowActionId ?? "n/a"}</div>
                </div>
              </div>

              <div className="mt-5 flex flex-wrap gap-2">
                {participants.length === 0 ? <StatusPill label="no participants" /> : null}
                {participants.map((participant) => (
                  <StatusPill key={participant} label={participant} />
                ))}
              </div>

              <div className="mt-6 grid gap-4">
                {discussion.rounds.map((round) => (
                  <article key={round.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                    <div className="flex flex-wrap items-center gap-3">
                      <StatusPill label={`round ${round.roundNumber}`} />
                      <StatusPill label={round.roundType} />
                      <StatusPill label={round.status} />
                      {round.facilitatorRole ? <StatusPill label={round.facilitatorRole} /> : null}
                      <span className="text-sm text-slate-300">
                        {formatDateTime(round.completedAt ?? round.createdAt)}
                      </span>
                    </div>
                    {round.summary ? (
                      <p className="mt-3 text-sm leading-7 text-slate-200">{round.summary}</p>
                    ) : null}
                    <div className="mt-4 grid gap-4 lg:grid-cols-2">
                      <JsonPanel title="Messages" value={round.messages} />
                      <JsonPanel title="Round payload" value={round.payload} />
                    </div>
                  </article>
                ))}
              </div>

              <div className="mt-5 grid gap-4 lg:grid-cols-2">
                <JsonPanel title="Discussion summary" value={discussion.summary ?? {}} />
                <JsonPanel title="Decision output" value={discussion.decisionOutput ?? {}} />
              </div>

              <div className="mt-5 flex flex-wrap gap-3">
                <Link
                  href={`/runs/${runId}/reviews`}
                  className="rounded-full border border-cyan-300/30 px-4 py-2 text-sm font-medium text-cyan-100"
                >
                  Reviews
                </Link>
                <Link
                  href={`/runs/${runId}/timeline`}
                  className="rounded-full border border-orange-300/30 px-4 py-2 text-sm font-medium text-orange-100"
                >
                  Timeline causale
                </Link>
                {discussion.decisions.length > 0 ? (
                  <Link
                    href={`/runs/${runId}/reports`}
                    className="rounded-full border border-rose-300/30 px-4 py-2 text-sm font-medium text-rose-100"
                  >
                    Decisions liees
                  </Link>
                ) : null}
              </div>
            </article>
          );
        })}
      </section>
    </div>
  );
}
