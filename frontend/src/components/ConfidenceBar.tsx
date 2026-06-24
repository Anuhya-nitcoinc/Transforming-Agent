export function ConfidenceBar({ value = 0 }: { value?: number }) {
  const color = value >= 0.85 ? "bg-success" : value >= 0.7 ? "bg-warning" : "bg-danger";
  return (
    <div className="h-2 rounded bg-line">
      <div className={`h-2 rounded ${color}`} style={{ width: `${Math.round(value * 100)}%` }} />
    </div>
  );
}
