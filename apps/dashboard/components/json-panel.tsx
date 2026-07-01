type JsonPanelProps = {
  title: string;
  value: unknown;
  defaultOpen?: boolean;
};

export function JsonPanel({ title, value, defaultOpen = false }: JsonPanelProps) {
  return (
    <details
      className="overflow-hidden rounded-2xl border border-white/10 bg-[#101723] shadow-[0_20px_80px_-30px_rgba(6,14,29,0.85)]"
      open={defaultOpen}
    >
      <summary className="cursor-pointer list-none px-4 py-3 text-sm font-semibold text-white">
        {title}
      </summary>
      <pre className="overflow-x-auto border-t border-white/10 bg-[#0b111c] p-4 text-xs leading-6 text-sky-100">
        {JSON.stringify(value, null, 2)}
      </pre>
    </details>
  );
}
