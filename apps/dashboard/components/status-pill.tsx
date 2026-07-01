type StatusPillProps = {
  label: string;
};

const COLOR_BY_STATUS: Record<string, string> = {
  created: "bg-sky-500/15 text-sky-200 ring-sky-400/30",
  running: "bg-amber-500/15 text-amber-100 ring-amber-400/30",
  completed: "bg-emerald-500/15 text-emerald-100 ring-emerald-400/30",
  failed: "bg-rose-500/15 text-rose-100 ring-rose-400/30",
  pending: "bg-slate-500/15 text-slate-100 ring-slate-400/30",
  skipped: "bg-zinc-500/15 text-zinc-100 ring-zinc-400/30",
  validated: "bg-emerald-500/15 text-emerald-100 ring-emerald-400/30",
  in_progress: "bg-amber-500/15 text-amber-100 ring-amber-400/30",
  not_started: "bg-sky-500/15 text-sky-200 ring-sky-400/30",
  blocked: "bg-rose-500/15 text-rose-100 ring-rose-400/30",
  needs_review: "bg-cyan-500/15 text-cyan-100 ring-cyan-400/30",
  needs_input: "bg-indigo-500/15 text-indigo-100 ring-indigo-400/30",
  needs_arbitration: "bg-orange-500/15 text-orange-100 ring-orange-400/30",
  rejected: "bg-rose-500/15 text-rose-100 ring-rose-400/30",
  cancelled: "bg-zinc-500/15 text-zinc-100 ring-zinc-400/30",
  superseded: "bg-zinc-500/15 text-zinc-100 ring-zinc-400/30",
  deprecated: "bg-zinc-500/15 text-zinc-100 ring-zinc-400/30",
  resolved: "bg-emerald-500/15 text-emerald-100 ring-emerald-400/30",
  ignored: "bg-zinc-500/15 text-zinc-100 ring-zinc-400/30",
  open: "bg-cyan-500/15 text-cyan-100 ring-cyan-400/30",
  required: "bg-rose-500/15 text-rose-100 ring-rose-400/30",
  recommended: "bg-cyan-500/15 text-cyan-100 ring-cyan-400/30",
  optional: "bg-zinc-500/15 text-zinc-100 ring-zinc-400/30",
  experimental: "bg-fuchsia-500/15 text-fuchsia-100 ring-fuchsia-400/30",
};

export function StatusPill({ label }: StatusPillProps) {
  const normalized = label.toLowerCase();
  const colorClass =
    COLOR_BY_STATUS[normalized] ?? "bg-zinc-500/15 text-zinc-100 ring-zinc-400/30";

  return (
    <span
      className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.24em] ring-1 ring-inset ${colorClass}`}
    >
      {normalized.replaceAll("_", " ")}
    </span>
  );
}
