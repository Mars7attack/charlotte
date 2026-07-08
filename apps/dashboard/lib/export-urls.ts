const ORCHESTRATOR_BASE_URL =
  process.env.NEXT_PUBLIC_ORCHESTRATOR_BASE_URL ??
  process.env.ORCHESTRATOR_BASE_URL ??
  "http://127.0.0.1:8000";

export function runExportUrl(runId: string, exportName: string): string {
  const baseUrl = ORCHESTRATOR_BASE_URL.replace(/\/$/, "");
  return `${baseUrl}/runs/${runId}/exports/${exportName}`;
}

export function runApiUrl(runId: string, path: string): string {
  const baseUrl = ORCHESTRATOR_BASE_URL.replace(/\/$/, "");
  const normalizedPath = path.replace(/^\//, "");
  return `${baseUrl}/runs/${runId}/${normalizedPath}`;
}
