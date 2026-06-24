import { AlertTriangle, CheckCircle2, Circle, Loader2, XCircle } from "lucide-react";

export type ProgressState = "pending" | "active" | "done" | "error" | "warning";

export function ProgressSteps({ steps }: { steps: { label: string; state: ProgressState }[] }) {
  return (
    <div className="card p-5">
      <h3 className="mb-4 font-bold">Pipeline Progress</h3>
      <div className="space-y-3">
        {steps.map((step) => (
          <div key={step.label} className="flex items-center gap-3 text-sm">
            {step.state === "done" && <CheckCircle2 className="text-success" size={18} />}
            {step.state === "active" && <Loader2 className="animate-spin text-info" size={18} />}
            {step.state === "warning" && <AlertTriangle className="text-warning" size={18} />}
            {step.state === "error" && <XCircle className="text-danger" size={18} />}
            {step.state === "pending" && <Circle className="text-muted" size={18} />}
            <span className={step.state === "pending" ? "text-muted" : "text-text"}>{step.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
