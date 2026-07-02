import {
  Decision,
  RoleSnapshot,
  ToolCall,
  Trigger,
  WorkflowAction,
  WorkSession,
} from "@prisma/client";

import { JsonPanel } from "@/components/json-panel";
import { StatusPill } from "@/components/status-pill";
import { formatDateTime } from "@/lib/format";

type ControlPlanePanelsProps = {
  triggers: Trigger[];
  workflowActions: WorkflowAction[];
  workSessions: WorkSession[];
  decisions: Decision[];
  roleSnapshots: RoleSnapshot[];
  toolCalls: ToolCall[];
};

export function ControlPlanePanels({
  triggers,
  workflowActions,
  workSessions,
  decisions,
  roleSnapshots,
  toolCalls,
}: ControlPlanePanelsProps) {
  return (
    <div className="space-y-6">
      <Panel title="Triggers" items={triggers.map((trigger) => ({
        id: trigger.id,
        label: trigger.triggerType,
        status: trigger.status,
        summary: trigger.reason,
        createdAt: trigger.createdAt,
        payload: trigger.payload,
      }))} />

      <Panel title="Actions" items={workflowActions.map((action) => ({
        id: action.id,
        label: action.actionType,
        status: action.status,
        summary: action.reason,
        createdAt: action.createdAt,
        payload: {
          triggerId: action.triggerId,
          inputPayload: action.inputPayload,
          outputPayload: action.outputPayload,
        },
      }))} />

      <Panel title="Work Sessions" items={workSessions.map((workSession) => ({
        id: workSession.id,
        label: workSession.sessionType ?? "work_session",
        status: workSession.status,
        summary: workSession.title,
        createdAt: workSession.createdAt,
        payload: {
          goalId: workSession.goalId,
          domain: workSession.domain,
          inputContextPackId: workSession.inputContextPackId,
          summary: workSession.summary,
          rollupReport: workSession.rollupReport,
        },
      }))} />

      <Panel title="Decisions" items={decisions.map((decision) => ({
        id: decision.id,
        label: decision.decisionType,
        status: decision.status,
        summary: decision.title,
        createdAt: decision.createdAt,
        payload: {
          goalId: decision.goalId,
          sourceAgentSessionId: decision.sourceAgentSessionId,
          sourceWorkSessionId: decision.sourceWorkSessionId,
          sourceDiscussionId: decision.sourceDiscussionId,
          sourceArbitrationAgentSessionId: decision.sourceArbitrationAgentSessionId,
          rationale: decision.rationale,
          alternatives: decision.alternativesConsidered,
          arbitrationPayload: decision.arbitrationPayload,
          payload: decision.payload,
        },
      }))} />

      <Panel title="Role Snapshots" items={roleSnapshots.map((snapshot) => ({
        id: snapshot.id,
        label: snapshot.role,
        status: "active",
        summary: `Snapshot ${snapshot.role}`,
        createdAt: snapshot.createdAt,
        payload: snapshot.content,
      }))} />

      <Panel title="Tool Calls" items={toolCalls.map((toolCall) => ({
        id: toolCall.id,
        label: toolCall.toolName,
        status: toolCall.status,
        summary: toolCall.outputSummary,
        createdAt: toolCall.createdAt,
        payload: {
          inputPayload: toolCall.inputPayload,
          outputPayload: toolCall.outputPayload,
          durationMs: toolCall.durationMs,
        },
      }))} />
    </div>
  );
}

type PanelItem = {
  id: string;
  label: string;
  status: string;
  summary: string;
  createdAt: Date;
  payload: unknown;
};

function Panel({ title, items }: { title: string; items: PanelItem[] }) {
  return (
    <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
      <h2 className="text-xl font-semibold text-white">{title}</h2>
      <div className="mt-5 space-y-4">
        {items.length === 0 ? (
          <p className="text-sm text-slate-300">Aucune donnee pour cette section.</p>
        ) : (
          items.map((item) => (
            <div key={item.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="flex flex-wrap items-center gap-3">
                <StatusPill label={item.label} />
                <StatusPill label={item.status} />
                <span className="text-sm text-slate-300">{formatDateTime(item.createdAt)}</span>
              </div>
              <p className="mt-3 text-sm text-slate-100">{item.summary}</p>
              <div className="mt-4">
                <JsonPanel title="Payload JSON" value={item.payload} />
              </div>
            </div>
          ))
        )}
      </div>
    </article>
  );
}
