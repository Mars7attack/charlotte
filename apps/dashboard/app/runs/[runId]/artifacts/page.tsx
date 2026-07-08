import Link from "next/link";
import { notFound } from "next/navigation";
import { Prisma } from "@prisma/client";

import { ArtifactVersionViewer } from "@/components/artifacts/artifact-version-viewer";
import { StatusPill } from "@/components/status-pill";
import { runApiUrl } from "@/lib/export-urls";
import { formatDateTime, formatInteger } from "@/lib/format";
import { getRunArtifacts, getRunDetail } from "@/lib/queries";

export const dynamic = "force-dynamic";

type ArtifactsPageProps = {
  params: Promise<{
    runId: string;
  }>;
};

type ArtifactSourceRefView = {
  source_type?: string;
  source_id?: string;
  output_contract?: string | null;
  validation_status?: string | null;
  content_hash?: string;
  label?: string | null;
};

type ArtifactVersionView = {
  id: string;
  versionNumber: number;
  title: string;
  content: string;
  contentFormat: string;
  summary: string;
  sourceRefs: ArtifactSourceRefView[];
  validationStatus?: string | null;
  validationErrors?: unknown;
  structuredPayload?: unknown;
  readinessPayload?: unknown;
  gapPayload?: unknown;
  reviewSignals: Array<{
    id: string;
    qualitySignal?: string | null;
    reviewKind?: string | null;
    validationStatus?: string | null;
    agentRole?: string | null;
  }>;
  revisedFromVersionNumber?: number | null;
  revisedVersionNumbers: number[];
  revisionReason?: string | null;
  revisionRequest?: unknown;
  createdAt: Date;
};

function normalizeSourceRefs(value: Prisma.JsonValue | null): ArtifactSourceRefView[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return value.flatMap((entry) => {
    if (!entry || typeof entry !== "object" || Array.isArray(entry)) {
      return [];
    }
    const source = entry as Record<string, unknown>;
    return [
      {
        source_type: typeof source.source_type === "string" ? source.source_type : undefined,
        source_id: typeof source.source_id === "string" ? source.source_id : undefined,
        output_contract:
          typeof source.output_contract === "string" ? source.output_contract : null,
        validation_status:
          typeof source.validation_status === "string" ? source.validation_status : null,
        content_hash: typeof source.content_hash === "string" ? source.content_hash : undefined,
        label: typeof source.label === "string" ? source.label : null,
      },
    ];
  });
}

function normalizeArtifactVersion(version: {
  id: string;
  versionNumber: number;
  title: string;
  content: string;
  contentFormat: string;
  summary: string;
  sourceRefs: Prisma.JsonValue;
  validationStatus: string | null;
  validationErrors: Prisma.JsonValue | null;
  structuredPayload: Prisma.JsonValue | null;
  reviewSessions?: Array<{
    id: string;
    qualitySignal: string | null;
    reviewKind: string | null;
    validationStatus: string | null;
    agent?: {
      role: string;
    } | null;
  }>;
  revisedFromVersion?: {
    versionNumber: number;
  } | null;
  revisedVersions?: Array<{
    versionNumber: number;
  }>;
  revisionReason?: string | null;
  revisionRequest?: Prisma.JsonValue | null;
  createdAt: Date;
}): ArtifactVersionView {
  return {
    id: version.id,
    versionNumber: version.versionNumber,
    title: version.title,
    content: version.content,
    contentFormat: version.contentFormat,
    summary: version.summary,
    sourceRefs: normalizeSourceRefs(version.sourceRefs),
    validationStatus: version.validationStatus,
    validationErrors: version.validationErrors,
    structuredPayload: version.structuredPayload,
    readinessPayload: (version as { readinessPayload?: Prisma.JsonValue | null }).readinessPayload,
    gapPayload: (version as { gapPayload?: Prisma.JsonValue | null }).gapPayload,
    reviewSignals:
      version.reviewSessions?.map((session) => ({
        id: session.id,
        qualitySignal: session.qualitySignal,
        reviewKind: session.reviewKind,
        validationStatus: session.validationStatus,
        agentRole: session.agent?.role ?? null,
      })) ?? [],
    revisedFromVersionNumber: version.revisedFromVersion?.versionNumber ?? null,
    revisedVersionNumbers:
      version.revisedVersions?.map((revisedVersion) => revisedVersion.versionNumber) ?? [],
    revisionReason: version.revisionReason ?? null,
    revisionRequest: version.revisionRequest,
    createdAt: version.createdAt,
  };
}

export default async function ArtifactsPage({ params }: ArtifactsPageProps) {
  const { runId } = await params;
  const [run, artifacts] = await Promise.all([getRunDetail(runId), getRunArtifacts(runId)]);
  const v1ArtifactCount = artifacts.filter((artifact) => artifact.artifactFamily === "v1").length;
  const finalReport = artifacts.find((artifact) => artifact.artifactKey === "07_final_report");

  if (!run) {
    notFound();
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-8 px-6 py-10 lg:px-10">
      <section className="rounded-[34px] border border-white/10 bg-[linear-gradient(150deg,_rgba(33,23,10,0.98),_rgba(13,18,28,0.98)),radial-gradient(circle_at_top_right,_rgba(251,191,36,0.18),_transparent_38%)] p-8">
        <Link href={`/runs/${runId}`} className="text-sm font-medium text-amber-200 hover:text-amber-100">
          ← Retour au run
        </Link>
        <div className="mt-4 space-y-3">
          <p className="text-xs uppercase tracking-[0.28em] text-amber-200">Artifacts</p>
          <h1 className="text-3xl font-semibold text-white">{run.title}</h1>
          <p className="max-w-3xl text-sm leading-7 text-slate-300">
            Livrables versionnes, y compris les artifacts V1, leurs readiness states, gaps explicites et la lecture markdown par version.
          </p>
          <div className="flex flex-wrap gap-3 text-sm text-slate-300">
            <span>{formatInteger(artifacts.length)} artifact(s)</span>
            <span>{formatInteger(v1ArtifactCount)} artifact(s) V1</span>
            <span>
              {formatInteger(
                artifacts.reduce((total, artifact) => total + artifact.versions.length, 0),
              )}{" "}
              version(s)
            </span>
            <span>Final report: {finalReport?.currentVersionId ? "present" : "missing"}</span>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              href={`/runs/${runId}/reviews`}
              className="rounded-full border border-cyan-300/30 px-4 py-2 text-sm font-medium text-cyan-100"
            >
              Reviews
            </Link>
            <Link
              href={`/runs/${runId}/discussions`}
              className="rounded-full border border-lime-300/30 px-4 py-2 text-sm font-medium text-lime-100"
            >
              Discussions
            </Link>
            <a
              href={runApiUrl(runId, "final-report")}
              className="rounded-full border border-emerald-300/30 px-4 py-2 text-sm font-medium text-emerald-100"
            >
              Final report
            </a>
          </div>
        </div>
      </section>

      <section className="space-y-6">
        {artifacts.length === 0 ? (
          <article className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6">
            <p className="text-sm text-slate-300">Aucun artifact n’a encore ete genere pour ce run.</p>
          </article>
        ) : null}

        {artifacts.map((artifact) => (
          <article key={artifact.id} className="rounded-[30px] border border-white/10 bg-[#0d1522]/90 p-6 shadow-[0_30px_90px_-42px_rgba(2,8,20,0.95)]">
            <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-3">
                  <StatusPill label={artifact.artifactKey} />
                  <StatusPill label={artifact.status} />
                  <StatusPill label={artifact.artifactType} />
                  {artifact.artifactFamily ? <StatusPill label={artifact.artifactFamily} /> : null}
                  {artifact.canonicalKey ? <StatusPill label={artifact.canonicalKey} /> : null}
                </div>
                <div>
                  <h2 className="text-2xl font-semibold text-white">{artifact.name}</h2>
                  <p className="mt-1 text-sm text-slate-300">
                    Owner {artifact.ownerAgent?.role ?? "n/a"} · Cree le {formatDateTime(artifact.createdAt)}
                  </p>
                </div>
              </div>
              <div className="rounded-[24px] border border-white/10 bg-white/5 px-5 py-4 text-sm text-slate-300">
                <div>Current version: {artifact.currentVersion ? `v${artifact.currentVersion.versionNumber}` : "n/a"}</div>
                <div>
                  Readiness:{" "}
                  {artifact.currentVersion &&
                  artifact.currentVersion.readinessPayload &&
                  typeof artifact.currentVersion.readinessPayload === "object" &&
                  !Array.isArray(artifact.currentVersion.readinessPayload)
                    ? String(
                        (artifact.currentVersion.readinessPayload as { readiness_status?: string })
                          .readiness_status ?? "n/a",
                      )
                    : "n/a"}
                </div>
                <div>Goal: {artifact.goalId ?? "n/a"}</div>
                <div>Workflow action: {artifact.workflowActionId ?? "n/a"}</div>
              </div>
            </div>

            <div className="mt-6">
              <ArtifactVersionViewer versions={artifact.versions.map(normalizeArtifactVersion)} />
            </div>
          </article>
        ))}
      </section>
    </main>
  );
}
