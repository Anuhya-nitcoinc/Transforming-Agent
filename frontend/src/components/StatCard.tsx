export function StatCard({
  label,
  value,
  sub,
  icon,
  accent = "#6C63FF",
  onClick,
}: {
  label: string;
  value: string | number;
  sub?: string;
  icon?: React.ReactNode;
  accent?: string;
  onClick?: () => void;
}) {
  return (
    <button onClick={onClick} className="card group w-full p-5 text-left transition hover:-translate-y-0.5 hover:border-accent/70">
      <div className="flex items-start justify-between">
        <div>
          <div className="text-sm font-semibold text-muted">{label}</div>
          <div className="mt-3 text-3xl font-black text-text">{value}</div>
          {sub && <div className="mt-2 text-sm text-muted">{sub}</div>}
        </div>
        <div className="rounded-xl p-3" style={{ color: accent, background: `${accent}18` }}>
          {icon}
        </div>
      </div>
    </button>
  );
}
