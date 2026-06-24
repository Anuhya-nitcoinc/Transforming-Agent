import { useQuery } from "@tanstack/react-query";
import { AlertCircle, LayoutDashboard, List, Loader2, Settings, Skull, Zap } from "lucide-react";
import { useEffect, useState } from "react";
import { NavLink } from "react-router-dom";
import { backend } from "../api/client";

const TERMINAL_STATUSES = ["completed", "delivered", "failed", "validation_failed", "delivery_failed"];
const ACTIVE_STATUSES = ["pending", "detecting", "detected", "mapping", "mapped", "transforming", "transformed", "delivering"];
const STATUS_LABELS: Record<string, string> = {
  pending: "Queued...",
  detecting: "Detecting format...",
  detected: "Format detected",
  mapping: "AI mapping...",
  mapped: "Mapping done",
  transforming: "Transforming...",
  transformed: "Transform done",
  delivering: "Delivering...",
};

export function Sidebar({ reviewCount = 0, dlqCount = 0 }: { reviewCount?: number; dlqCount?: number }) {
  const [processingFile, setProcessingFile] = useState<string | null>(null);
  const [processingStatus, setProcessingStatus] = useState<string | null>(null);
  const { data: health, isError } = useQuery({
    queryKey: ["health"],
    queryFn: async () => (await backend.get("/api/v1/health")).data,
    refetchInterval: 30000,
    retry: false,
  });

  useEffect(() => {
    const checkProcessing = () => {
      const savedId = sessionStorage.getItem("upload_execution_id");
      const savedName = sessionStorage.getItem("upload_file_name");
      const savedStatus = sessionStorage.getItem("upload_status");

      if (savedId && savedName && savedStatus && ACTIVE_STATUSES.includes(savedStatus)) {
        setProcessingFile(savedName);
        setProcessingStatus(savedStatus);
      } else if (!savedStatus || TERMINAL_STATUSES.includes(savedStatus)) {
        setProcessingFile(null);
        setProcessingStatus(null);
      }
    };

    checkProcessing();
    const interval = window.setInterval(checkProcessing, 3000);
    return () => window.clearInterval(interval);
  }, []);

  const item = ({ isActive }: { isActive: boolean }) =>
    `flex items-center justify-between rounded-xl px-3 py-2.5 text-sm font-semibold transition ${
      isActive ? "bg-accent text-white" : "text-muted hover:bg-card hover:text-text"
    }`;

  const shortFile = processingFile && processingFile.length > 20 ? `${processingFile.substring(0, 20)}...` : processingFile;

  return (
    <aside className="sticky top-0 flex h-screen w-64 flex-col border-r border-line bg-panel p-4">
      <div className="p-3 text-lg font-black text-accent">Transform Platform</div>
      <nav className="space-y-1">
        <NavLink className={item} to="/">
          <span className="flex gap-2"><LayoutDashboard size={18} />Dashboard</span>
        </NavLink>
        <NavLink className={item} to="/upload">
          <span className="flex gap-2"><Zap size={18} />Upload File</span>
          {processingFile && <span className="h-2 w-2 animate-pulse rounded-full bg-info" />}
        </NavLink>
        <NavLink className={item} to="/executions">
          <span className="flex gap-2"><List size={18} />Executions</span>
        </NavLink>
        <NavLink className={item} to="/review">
          <span className="flex gap-2"><AlertCircle size={18} />Review</span>
          {reviewCount > 0 && <b className="rounded-full bg-[#3D1A1A] px-2 text-danger">{reviewCount}</b>}
        </NavLink>
        <NavLink className={item} to="/integrations">
          <span className="flex gap-2"><Settings size={18} />Integrations</span>
        </NavLink>
        <NavLink className={item} to="/dlq">
          <span className="flex gap-2"><Skull size={18} />DLQ</span>
          {dlqCount > 0 && <b className="rounded-full bg-[#3D2B00] px-2 text-warning">{dlqCount}</b>}
        </NavLink>
      </nav>
      <div className="mt-auto border-t border-line p-3 text-xs text-muted">
        <div className="mb-2 flex items-center gap-2">
          <span className={`h-2 w-2 rounded-full ${isError ? "bg-danger" : "bg-success"}`} />
          {isError ? "API Offline" : "API Connected"}
        </div>
        <div>Environment: {health?.environment || "dev"}</div>
        {processingFile && (
          <div className="mt-3 rounded-lg border border-info/30 bg-[#003A4D] p-2 text-info">
            <div className="flex items-center gap-2 font-semibold"><Loader2 className="animate-spin" size={14} />Processing: {shortFile}</div>
            <div className="mt-1 text-[11px]">{STATUS_LABELS[processingStatus || ""] || processingStatus}</div>
          </div>
        )}
        <div className="mt-2">Version: {health?.version || "v0.1.0"}</div>
      </div>
    </aside>
  );
}
