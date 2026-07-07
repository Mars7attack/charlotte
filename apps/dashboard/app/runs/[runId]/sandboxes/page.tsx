import Link from "next/link";
import { notFound } from "next/navigation";

import { JsonPanel } from "@/components/json-panel";
import { MetricCard } from "@/components/metric-card";
import { StatusPill } from "@/components/status-pill";
import { formatDateTime, formatInteger } from "@/lib/format";
import { getRunSandboxes } from "@/lib/queries";

export const dynamic = "force-dynamic";

type SandboxesPageProps = {
  params: Promise<{
    runId: string;
  }>;
};

export default async function SandboxesPage({ params }: SandboxesPageProps) {
  const { runId } = await params;
  const data = await getRunSandboxes(runId);

  if (!data.run) {
    notFound();
  }

  const commandCount = data.sandboxes.reduce((total, sandbox) => total + sandbox.commands.length, 0);
  const artifactCount = data.sandboxes.reduce((total, sandbox) => total + sandbox.artifacts.length, 0);
  const failures = data.sandboxes.reduce(
    (total, sandbox) =>
      total + sandbox.commands.filter((command) => command.status === "FAILED" || command.status === "TIMED_OUT").length,
    0,
  );

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-6 py-10 lg:px-10">
      <section className="rounded-[30px] border border-white/10 bg-[#0d1522]/95 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <Link href={`/runs/${data.run.id}`} className="text-sm font-medium text-sky-200 hover:text-sky-100">
              ← Run detail
            </Link>
            <h1 className="mt-4 text-3xl font-semibold text-white">Sandbox Cockpit</h1>
            <p className="mt-2 max-w-3xl text-sm leading-7 text-slate-300">{data.run.title}</p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:min-w-[520px]">
            <MetricCard label="Sessions" value={formatInteger(data.sandboxes.length)} />
            <MetricCard label="Commands" value={formatInteger(commandCount)} hint={`${formatInteger(failures)} failing`} />
            <MetricCard label="Artifacts" value={formatInteger(artifactCount)} />
            <MetricCard label="Tool Calls" value={formatInteger(data.toolCalls.length)} />
            <MetricCard label="Grants" value={formatInteger(data.grants.length)} />
            <MetricCard label="Repo Tasks" value={formatInteger(data.repoTasks.length)} />
          </div>
        </div>
      </section>

      <section className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="space-y-6">
          {data.sandboxes.map((sandbox) => (
            <article key={sandbox.id} className="rounded-[26px] border border-white/10 bg-[#0d1522]/90 p-6">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div className="flex flex-wrap items-center gap-3">
                  <StatusPill label={sandbox.status} />
                  <span className="text-sm font-medium text-white">{sandbox.provider}</span>
                  <span className="text-sm text-slate-300">{formatDateTime(sandbox.startedAt)}</span>
                </div>
                <span className="text-xs text-slate-400">{sandbox.id}</span>
              </div>
              <div className="mt-4 grid gap-4 sm:grid-cols-3">
                <MetricCard label="Commands" value={formatInteger(sandbox.commands.length)} />
                <MetricCard label="Artifacts" value={formatInteger(sandbox.artifacts.length)} />
                <MetricCard label="Tools" value={formatInteger(sandbox.toolCalls.length)} />
              </div>
              <div className="mt-5 grid gap-4">
                <JsonPanel title="Capabilities" value={sandbox.capabilities} />
                <JsonPanel
                  title="Workspace"
                  value={{
                    workspacePath: sandbox.workspacePath,
                    artifactsPath: sandbox.artifactsPath,
                    snapshotPath: sandbox.snapshotPath,
                    statusReason: sandbox.statusReason,
                  }}
                />
              </div>
              <div className="mt-5 space-y-4">
                {sandbox.commands.map((command) => (
                  <div key={command.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                    <div className="flex flex-wrap items-center gap-3">
                      <StatusPill label={command.status} />
                      <span className="text-sm text-slate-200">{command.command}</span>
                      <span className="text-sm text-slate-400">{command.durationMs ?? "n/a"} ms</span>
                    </div>
                    <div className="mt-4 grid gap-4 lg:grid-cols-2">
                      <JsonPanel title="stdout" value={command.stdoutPreview ?? ""} />
                      <JsonPanel title="stderr" value={command.stderrPreview ?? ""} />
                      <JsonPanel title="files changed" value={command.filesChanged} />
                      <JsonPanel title="artifacts" value={command.artifactsCreated} />
                    </div>
                  </div>
                ))}
              </div>
            </article>
          ))}
        </div>

        <div className="space-y-6">
          <article className="rounded-[26px] border border-white/10 bg-[#0d1522]/90 p-6">
            <h2 className="text-xl font-semibold text-white">Capability Grants</h2>
            <div className="mt-5 space-y-4">
              {data.grants.map((grant) => (
                <div key={grant.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="flex flex-wrap items-center gap-3">
                    <StatusPill label={grant.status} />
                    <span className="text-sm text-slate-300">{grant.preset ?? "custom"}</span>
                  </div>
                  <div className="mt-4 grid gap-4">
                    <JsonPanel title="requested" value={grant.requestedCapabilities} />
                    <JsonPanel title="granted" value={grant.grantedCapabilities} />
                    <JsonPanel title="denied" value={grant.deniedCapabilities} />
                  </div>
                </div>
              ))}
            </div>
          </article>

          <article className="rounded-[26px] border border-white/10 bg-[#0d1522]/90 p-6">
            <h2 className="text-xl font-semibold text-white">Repo Tasks</h2>
            <div className="mt-5 space-y-4">
              {data.repoTasks.map((task) => (
                <div key={task.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="flex flex-wrap items-center gap-3">
                    <StatusPill label={task.status} />
                    <span className="text-sm text-slate-300">{task.targetType}</span>
                    <span className="text-sm text-white">{task.targetRef}</span>
                  </div>
                  <div className="mt-4">
                    <JsonPanel title="report" value={task.reportPayload} />
                  </div>
                </div>
              ))}
            </div>
          </article>

          <article className="rounded-[26px] border border-white/10 bg-[#0d1522]/90 p-6">
            <h2 className="text-xl font-semibold text-white">Tool Calls</h2>
            <div className="mt-5 space-y-4">
              {data.toolCalls.map((toolCall) => (
                <div key={toolCall.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="flex flex-wrap items-center gap-3">
                    <StatusPill label={toolCall.status} />
                    <span className="text-sm font-medium text-white">{toolCall.toolName}</span>
                    <span className="text-sm text-slate-400">{toolCall.durationMs ?? "n/a"} ms</span>
                  </div>
                  <p className="mt-3 text-sm text-slate-300">{toolCall.inputSummary ?? "n/a"}</p>
                  <p className="mt-2 text-sm text-slate-200">{toolCall.outputSummary}</p>
                  {toolCall.errorSummary ? <p className="mt-2 text-sm text-rose-200">{toolCall.errorSummary}</p> : null}
                </div>
              ))}
            </div>
          </article>
        </div>
      </section>
    </main>
  );
}
