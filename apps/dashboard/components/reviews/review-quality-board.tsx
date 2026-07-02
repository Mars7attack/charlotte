import Link from "next/link";

import { JsonPanel } from "@/components/json-panel";
import { MetricCard } from "@/components/metric-card";
import { StatusPill } from "@/components/status-pill";
import { formatDateTime, formatInteger } from "@/lib/format";

type JsonRecord = Record<string, unknown>;

type ReviewBoardSession = {
  id: string;
  outputContract: string | null;
  reviewKind: string | null;
  qualitySignal: string | null;
  summary: string | null;
  outputPayload: unknown;
  validationStatus: string | null;
  validationErrors: unknown;
  createdAt: Date;
  workflowActionId: string | null;
  reviewedArtifactId: string | null;
  reviewedArtifactVersionId: string | null;
  agent: {
    role: string;
    label: string;
  } | null;
  reviewedArtifact?: {
    name: string;
    artifactKey: string;
  } | null;
  reviewedArtifactVersion?: {
    versionNumber: number;
    title: string;
  } | null;
  modelCalls: Array<{
    id: string;
    inputTokens: number | null;
    outputTokens: number | null;
    status: string;
  }>;
  proposedDecisions: Array<{
    id: string;
    title: string;
    status: string;
  }>;
};

type ArbitrationBoardSession = {
  id: string;
  outputContract: string | null;
  summary: string | null;
  outputPayload: unknown;
  validationStatus: string | null;
  createdAt: Date;
  workflowActionId: string | null;
  agent: {
    role: string;
    label: string;
  } | null;
  modelCalls: Array<{
    id: string;
    inputTokens: number | null;
    outputTokens: number | null;
    status: string;
  }>;
  arbitratedDecisions: Array<{
    id: string;
    title: string;
    status: string;
    rationale: string;
  }>;
};

type ReviewQualityBoardProps = {
  runId: string;
  reviews: ReviewBoardSession[];
  arbitrations: ArbitrationBoardSession[];
};

function asRecord(value: unknown): JsonRecord {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as JsonRecord)
    : {};
}

function countArrayField(payload: unknown, field: string): number {
  const value = asRecord(payload)[field];
  return Array.isArray(value) ? value.length : 0;
}

function firstString(payload: unknown, fields: string[]): string | null {
  const record = asRecord(payload);
  for (const field of fields) {
    const value = record[field];
    if (typeof value === "string" && value.length > 0) {
      return value;
    }
  }
  return null;
}

function modelTokenTotal(
  calls: Array<{ inputTokens: number | null; outputTokens: number | null }>,
): number {
  return calls.reduce(
    (total, call) => total + (call.inputTokens ?? 0) + (call.outputTokens ?? 0),
    0,
  );
}

export function ReviewQualityBoard({
  runId,
  reviews,
  arbitrations,
}: ReviewQualityBoardProps) {
  const reviewsNeedingAction = reviews.filter((review) => {
    const signal = (review.qualitySignal ?? firstString(review.outputPayload, ["quality_signal"]))
      ?.toLowerCase()
      .replaceAll("-", "_");
    return signal === "needs_revision" || signal === "needs_arbitration" || signal === "blocked";
  });
  const contradictionCount = reviews.reduce(
    (total, review) => total + countArrayField(review.outputPayload, "contradictions"),
    0,
  );

  return (
    <div className="space-y-8">
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Reviews" value={formatInteger(reviews.length)} />
        <MetricCard
          label="Needs Action"
          value={formatInteger(reviewsNeedingAction.length)}
          hint="revision, arbitration or blocked"
        />
        <MetricCard label="Contradictions" value={formatInteger(contradictionCount)} />
        <MetricCard label="Arbitrations" value={formatInteger(arbitrations.length)} />
      </section>

      <section className="space-y-5">
        {reviews.length === 0 ? (
          <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6">
            <p className="text-sm text-slate-300">
              Aucune review Phase 05 n&apos;est encore rattachee a ce run.
            </p>
          </article>
        ) : null}

        {reviews.map((review) => {
          const payloadSignal =
            review.qualitySignal ??
            firstString(review.outputPayload, ["quality_signal", "final_recommendation"]) ??
            "n/a";
          const targetLabel =
            review.reviewedArtifact?.name ??
            review.reviewedArtifactVersion?.title ??
            review.reviewedArtifactId ??
            "cross-run review";

          return (
            <article
              key={review.id}
              className="rounded-[30px] border border-cyan-300/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]"
            >
              <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center gap-3">
                    <StatusPill label={payloadSignal} />
                    <StatusPill label={review.validationStatus ?? "unknown"} />
                    <StatusPill label={review.reviewKind ?? review.outputContract ?? "review"} />
                    <span className="text-sm text-slate-300">
                      {formatDateTime(review.createdAt)}
                    </span>
                  </div>
                  <div>
                    <h2 className="text-xl font-semibold text-white">{targetLabel}</h2>
                    <p className="mt-1 text-sm text-slate-300">
                      {review.agent?.role ?? "review_supervisor"} · {review.summary ?? "No summary"}
                    </p>
                  </div>
                </div>
                <div className="rounded-[24px] border border-white/10 bg-white/5 px-5 py-4 text-sm text-slate-300">
                  <div>Workflow action: {review.workflowActionId ?? "n/a"}</div>
                  <div>Model calls: {formatInteger(review.modelCalls.length)}</div>
                  <div>Tokens: {formatInteger(modelTokenTotal(review.modelCalls))}</div>
                </div>
              </div>

              <div className="mt-5 grid gap-4 lg:grid-cols-3">
                <MetricCard
                  label="Contradictions"
                  value={formatInteger(countArrayField(review.outputPayload, "contradictions"))}
                />
                <MetricCard
                  label="Risks"
                  value={formatInteger(countArrayField(review.outputPayload, "risks"))}
                />
                <MetricCard
                  label="Revision Requests"
                  value={formatInteger(
                    countArrayField(review.outputPayload, "artifact_revision_requests"),
                  )}
                />
              </div>

              <div className="mt-5 grid gap-4 lg:grid-cols-2">
                <JsonPanel title="Review payload" value={review.outputPayload ?? {}} />
                <JsonPanel title="Validation errors" value={review.validationErrors ?? []} />
              </div>

              <div className="mt-5 flex flex-wrap gap-3">
                <Link
                  href={`/runs/${runId}/timeline`}
                  className="rounded-full border border-orange-300/30 px-4 py-2 text-sm font-medium text-orange-100"
                >
                  Timeline causale
                </Link>
                <Link
                  href={`/runs/${runId}/artifacts`}
                  className="rounded-full border border-amber-300/30 px-4 py-2 text-sm font-medium text-amber-100"
                >
                  Artifacts sources
                </Link>
                {review.proposedDecisions.length > 0 ? (
                  <Link
                    href={`/runs/${runId}/reports`}
                    className="rounded-full border border-rose-300/30 px-4 py-2 text-sm font-medium text-rose-100"
                  >
                    Decisions proposees
                  </Link>
                ) : null}
              </div>
            </article>
          );
        })}
      </section>

      <section className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold text-white">Arbitrations</h2>
            <p className="mt-1 text-sm text-slate-300">
              Project Director arbitration results and decision updates derived from agent sessions.
            </p>
          </div>
          <Link
            href={`/runs/${runId}/discussions`}
            className="rounded-full border border-lime-300/30 px-4 py-2 text-sm font-medium text-lime-100"
          >
            Discussions
          </Link>
        </div>

        <div className="mt-5 grid gap-4 lg:grid-cols-2">
          {arbitrations.length === 0 ? (
            <p className="text-sm text-slate-300">Aucune arbitration formelle pour ce run.</p>
          ) : null}
          {arbitrations.map((arbitration) => (
            <article key={arbitration.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="flex flex-wrap items-center gap-3">
                <StatusPill label={arbitration.validationStatus ?? "unknown"} />
                <StatusPill label={arbitration.agent?.role ?? "project_director"} />
                <span className="text-sm text-slate-300">
                  {formatDateTime(arbitration.createdAt)}
                </span>
              </div>
              <p className="mt-3 text-sm leading-7 text-slate-200">
                {arbitration.summary ?? "Arbitration result persisted as output payload."}
              </p>
              <p className="mt-2 text-sm text-slate-300">
                Decisions updated: {formatInteger(arbitration.arbitratedDecisions.length)} · Tokens:{" "}
                {formatInteger(modelTokenTotal(arbitration.modelCalls))}
              </p>
              <div className="mt-4">
                <JsonPanel title="Arbitration payload" value={arbitration.outputPayload ?? {}} />
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
