import { Decision, Event, Trigger, WorkflowAction } from "@prisma/client";

import { JsonPanel } from "@/components/json-panel";
import { StatusPill } from "@/components/status-pill";
import { formatDateTime } from "@/lib/format";

type TimelineFeedProps = {
  events: Event[];
  triggers: Trigger[];
  workflowActions: WorkflowAction[];
  decisions: Decision[];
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
