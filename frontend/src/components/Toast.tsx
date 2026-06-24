export type ToastKind = "success" | "warning" | "error" | "info";

export type ToastItem = {
  id: number;
  kind: ToastKind;
  message: string;
};

const colors: Record<ToastKind, string> = {
  success: "border-success/40 bg-[#003D35] text-success",
  warning: "border-warning/40 bg-[#3D2B00] text-warning",
  error: "border-danger/40 bg-[#3D1A1A] text-danger",
  info: "border-info/40 bg-[#003A4D] text-info",
};

export function ToastStack({ toasts }: { toasts: ToastItem[] }) {
  return (
    <div className="fixed right-5 top-5 z-50 space-y-3">
      {toasts.map((toast) => (
        <div key={toast.id} className={`w-80 rounded-xl border px-4 py-3 text-sm font-semibold shadow-2xl ${colors[toast.kind]}`}>
          {toast.message}
        </div>
      ))}
    </div>
  );
}
