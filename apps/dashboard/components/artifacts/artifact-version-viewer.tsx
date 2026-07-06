"use client";

import { useState } from "react";

import { JsonPanel } from "@/components/json-panel";
import { StatusPill } from "@/components/status-pill";
import { MarkdownDocument } from "@/components/artifacts/markdown-document";
import { formatDateTime } from "@/lib/format";

type ArtifactVersionShape = {
  id: string;
  versionNumber: number;
  title: string;
  content: string;
  contentFormat: string;
  summary: string;
  sourceRefs: Array<{
    source_type?: string;
    source_id?: string;
    output_contract?: string | null;
    validation_status?: string | null;
    content_hash?: string;
    label?: string | null;
  }>;
  validationStatus?: string | null;
  validationErrors?: unknown;
  structuredPayload?: unknown;
  readinessPayload?: unknown;
  gapPayload?: unknown;
  reviewSignals?: Array<{
    id: string;
    qualitySignal?: string | null;
    reviewKind?: string | null;
    validationStatus?: string | null;
    agentRole?: string | null;
  }>;
  revisedFromVersionNumber?: number | null;
  revisedVersionNumbers?: number[];
  revisionReason?: string | null;
  revisionRequest?: unknown;
  createdAt: Date;
};

type ArtifactVersionViewerProps = {
  versions: ArtifactVersionShape[];
};

export function ArtifactVersionViewer({ versions }: ArtifactVersionViewerProps) {
  const [selectedVersionId, setSelectedVersionId] = useState(versions.at(-1)?.id ?? "");
  const selectedVersion =
    versions.find((version) => version.id === selectedVersionId) ?? versions.at(-1) ?? null;

  if (!selectedVersion) {
    return <p className="text-sm text-slate-300">Aucune version disponible.</p>;
  }

  return (
    <div className="space-y-5">
      {versions.length > 1 ? (
        <label className="flex flex-col gap-2 text-sm text-slate-300">
          <span className="font-medium text-slate-100">Version visible</span>
          <select
            value={selectedVersion.id}
            onChange={(event) => setSelectedVersionId(event.target.value)}
            className="rounded-2xl border border-white/10 bg-[#0b111c] px-4 py-3 text-sm text-white outline-none"
          >
            {versions.map((version) => (
              <option key={version.id} value={version.id}>
                v{version.versionNumber} · {formatDateTime(version.createdAt)}
              </option>
            ))}
          </select>
        </label>
      ) : null}

      <div className="flex flex-wrap items-center gap-3">
        <StatusPill label={`v${selectedVersion.versionNumber}`} />
        <StatusPill label={selectedVersion.contentFormat} />
        <StatusPill label={selectedVersion.validationStatus ?? "n/a"} />
        {selectedVersion.readinessPayload && typeof selectedVersion.readinessPayload === "object" ? (
          <StatusPill
            label={String(
              (selectedVersion.readinessPayload as { readiness_status?: string }).readiness_status ??
                "readiness",
            )}
          />
        ) : null}
        {selectedVersion.revisedFromVersionNumber ? (
          <StatusPill label={`revision of v${selectedVersion.revisedFromVersionNumber}`} />
        ) : null}
        <span className="text-sm text-slate-300">{formatDateTime(selectedVersion.createdAt)}</span>
      </div>

      {(selectedVersion.reviewSignals?.length ?? 0) > 0 || selectedVersion.revisionReason ? (
        <section className="rounded-[24px] border border-cyan-300/10 bg-[#0f1624] p-5">
          <h3 className="text-base font-semibold text-white">Reviews & revisions</h3>
          <div className="mt-4 grid gap-3 lg:grid-cols-2">
            {selectedVersion.reviewSignals?.map((review) => (
              <div key={review.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                <div className="flex flex-wrap items-center gap-3">
                  <StatusPill label={review.qualitySignal ?? "review"} />
                  <StatusPill label={review.validationStatus ?? "unknown"} />
                  <StatusPill label={review.agentRole ?? "review_supervisor"} />
                </div>
                <p className="mt-2 text-sm text-slate-300">
                  {review.reviewKind ?? "artifact review"}
                </p>
              </div>
            ))}
            {selectedVersion.revisionReason ? (
              <div className="rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-slate-200">
                <StatusPill label="revision requested" />
                <p className="mt-3 leading-7">{selectedVersion.revisionReason}</p>
                {selectedVersion.revisedVersionNumbers?.length ? (
                  <p className="mt-2 text-slate-300">
                    Revised by v{selectedVersion.revisedVersionNumbers.join(", v")}
                  </p>
                ) : null}
              </div>
            ) : null}
          </div>
        </section>
      ) : null}

      <MarkdownDocument content={selectedVersion.content} />

      <section className="rounded-[24px] border border-white/10 bg-[#0f1624] p-5">
        <h3 className="text-base font-semibold text-white">Sources</h3>
        <div className="mt-4 space-y-3">
          {selectedVersion.sourceRefs.map((source, index) => (
            <div key={`${source.source_id ?? "source"}-${index}`} className="rounded-2xl border border-white/10 bg-white/5 p-4">
              <div className="flex flex-wrap items-center gap-3">
                <StatusPill label={source.source_type ?? "source"} />
                <StatusPill label={source.validation_status ?? "n/a"} />
                <span className="text-sm text-white">{source.label ?? source.source_id ?? "unknown"}</span>
              </div>
              <p className="mt-2 text-sm text-slate-300">
                {source.output_contract ?? "no contract"} · hash {source.content_hash?.slice(0, 12) ?? "n/a"}
              </p>
            </div>
          ))}
        </div>
      </section>

      <div className="grid gap-4 lg:grid-cols-2">
        <JsonPanel title="Structured payload" value={selectedVersion.structuredPayload ?? {}} />
        <JsonPanel title="Readiness / gaps" value={selectedVersion.readinessPayload ?? selectedVersion.gapPayload ?? {}} />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <JsonPanel
          title="Revision request"
          value={selectedVersion.revisionRequest ?? selectedVersion.validationErrors ?? []}
        />
      </div>
    </div>
  );
}
