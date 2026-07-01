type MetricCardProps = {
  label: string;
  value: string;
  hint?: string;
};

export function MetricCard({ label, value, hint }: MetricCardProps) {
  return (
    <article className="rounded-[28px] border border-white/10 bg-white/5 p-5 shadow-[0_24px_60px_-24px_rgba(0,0,0,0.4)] backdrop-blur">
      <p className="text-[0.7rem] font-semibold uppercase tracking-[0.26em] text-slate-300">
        {label}
      </p>
      <p className="mt-3 text-3xl font-semibold text-white">{value}</p>
      {hint ? <p className="mt-2 text-sm text-slate-300">{hint}</p> : null}
    </article>
  );
}
