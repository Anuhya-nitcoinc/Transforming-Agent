export const STATUS_CONFIG: Record<string, { label: string; color: string; bg: string; step: number }> = {
  pending: { label: "Pending", color: "#8B92B8", bg: "#1A1D2E", step: 0 },
  detecting: { label: "Detecting format", color: "#4FC3F7", bg: "#003A4D", step: 1 },
  detected: { label: "Format detected", color: "#4FC3F7", bg: "#003A4D", step: 1 },
  mapping: { label: "AI mapping...", color: "#6C63FF", bg: "#1A1840", step: 2 },
  mapped: { label: "Mapping complete", color: "#6C63FF", bg: "#1A1840", step: 2 },
  manual_review: { label: "Needs review", color: "#FFB547", bg: "#3D2B00", step: 2 },
  transforming: { label: "Transforming...", color: "#6C63FF", bg: "#1A1840", step: 3 },
  transformed: { label: "Transformed", color: "#6C63FF", bg: "#1A1840", step: 3 },
  delivering: { label: "Delivering...", color: "#00D4AA", bg: "#003D35", step: 4 },
  completed: { label: "Completed", color: "#00D4AA", bg: "#003D35", step: 5 },
  delivered: { label: "Delivered", color: "#00D4AA", bg: "#003D35", step: 5 },
  failed: { label: "Failed", color: "#FF6B6B", bg: "#3D1A1A", step: -1 },
  validation_failed: { label: "Validation failed", color: "#FF6B6B", bg: "#3D1A1A", step: -1 },
};

export function StatusBadge({ status }: { status?: string }) {
  const config = STATUS_CONFIG[status || ""] || { label: status || "unknown", color: "#8B92B8", bg: "#1A1D2E" };
  return (
    <span className="rounded-full px-2 py-1 text-xs font-semibold" style={{ color: config.color, background: config.bg }}>
      {config.label}
    </span>
  );
}
