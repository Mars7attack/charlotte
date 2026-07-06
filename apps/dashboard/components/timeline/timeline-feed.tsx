import { AgentSession, Artifact, Decision, Event, Trigger, WorkflowAction, WorkSession } from "@prisma/client";

import { JsonPanel } from "@/components/json-panel";
import { StatusPill } from "@/components/status-pill";
import { formatDateTime } from "@/lib/format";

type TimelineFeedProps = {
  events: Event[];
  triggers: Trigger[];
  workflowActions: WorkflowAction[];
  decisions: Decision[];
  workSessions?: WorkSession[];
  artifacts?: Artifact[];
  reviewSessions?: AgentSession[];
};

type TimelineItem = {
  id: string;
  type: string;
  label: string;
  status: string;
  summary: string;
  payload: unknown;
  createdAt: Date;
};

export function TimelineFeed({
  events,
  triggers,
  workflowActions,
  decisions,
  workSessions = [],
  artifacts = [],
  reviewSessions = [],
}: TimelineFeedProps) {
  const items: TimelineItem[] = [
    ...events.map((event) => ({
      id: event.id,
      type: "event",
      label: event.eventType,
      status: event.sourceType,
      summary: event.summary,
      payload: event.payload,
      createdAt: event.createdAt,
    })),
    ...triggers.map((trigger) => ({
      id: trigger.id,
      type: "trigger",
      label: trigger.triggerType,
      status: trigger.status,
      summary: trigger.reason,
      payload: {
        sourceType: trigger.sourceType,
        sourceId: trigger.sourceId,
        dedupeKey: trigger.dedupeKey,
        payload: trigger.payload,
      },
      createdAt: trigger.createdAt,
    })),
    ...workflowActions.map((action) => ({
      id: action.id,
      type: "workflow_action",
      label: action.actionType,
      status: action.status,
      summary: action.reason,
      payload: {
        triggerId: action.triggerId,
        inputPayload: action.inputPayload,
        outputPayload: action.outputPayload,
      },
      createdAt: action.createdAt,
    })),
    ...decisions.map((decision) => ({
      id: decision.id,
      type: "decision",
      label: decision.decisionType,
      status: decision.status,
      summary: decision.title,
      payload: {
        goalId: decision.goalId,
        rationale: decision.rationale,
        payload: decision.payload,
      },
      createdAt: decision.createdAt,
    })),
    ...workSessions.map((workSession) => ({
      id: workSession.id,
      type: "work_session",
      label: workSession.sessionType ?? "work_session",
      status: workSession.status,
      summary: workSession.title,
      payload: {
        domain: workSession.domain,
        goalId: workSession.goalId,
        workflowActionId: workSession.workflowActionId,
        summary: workSession.summary,
        sourceRefs: workSession.sourceRefs,
      },
      createdAt: workSession.createdAt,
    })),
    ...artifacts.map((artifact) => ({
      id: artifact.id,
      type: "artifact",
      label: artifact.artifactKey,
      status: artifact.status,
      summary: artifact.name,
      payload: {
        artifactType: artifact.artifactType,
        artifactFamily: artifact.artifactFamily,
        canonicalKey: artifact.canonicalKey,
        currentVersionId: artifact.currentVersionId,
      },
      createdAt: artifact.createdAt,
    })),
    ...reviewSessions.map((session) => ({
      id: session.id,
      type: "review_session",
      label: session.reviewKind ?? session.outputContract ?? "review",
      status: session.qualitySignal ?? session.validationStatus ?? session.status,
      summary: session.summary ?? "review session",
      payload: {
        workflowActionId: session.workflowActionId,
        reviewedArtifactId: session.reviewedArtifactId,
        reviewedArtifactVersionId: session.reviewedArtifactVersionId,
        outputPayload: session.outputPayload,
      },
      createdAt: session.createdAt,
    })),
  ].sort((left, right) => left.createdAt.getTime() - right.createdAt.getTime());

  return (
    <div className="space-y-4">
      {items.map((item) => (
        <article
          key={`${item.type}-${item.id}`}
          className="rounded-[24px] border border-white/10 bg-white/5 p-4"
        >
          <div className="flex flex-wrap items-center gap-3">
            <StatusPill label={item.label} />
            <StatusPill label={item.status} />
            <span className="text-xs uppercase tracking-[0.22em] text-slate-400">
              {item.type}
            </span>
            <span className="text-sm text-slate-300">{formatDateTime(item.createdAt)}</span>
          </div>
          <p className="mt-3 text-sm leading-7 text-slate-100">{item.summary}</p>
          <div className="mt-4">
            <JsonPanel title="Payload JSON" value={item.payload} />
          </div>
        </article>
      ))}
    </div>
  );
}
