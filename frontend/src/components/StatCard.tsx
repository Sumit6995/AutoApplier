export function StatCard({
  label,
  value,
  icon,
}: {
  label: string;
  value: string | number;
  icon: string;
}) {
  return (
    <div className="rounded-2xl border border-white/5 bg-ink-900/70 p-4 shadow-glow">
      <div className="flex items-center justify-between">
        <span className="text-xs uppercase tracking-wide text-slate-400">{label}</span>
        <span className="material-icons-outlined text-accent">{icon}</span>
      </div>
      <div className="mt-2 font-display text-3xl font-semibold text-white">{value}</div>
    </div>
  );
}
