import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { getExecutionLogs, getExecutions } from "../api/executions";
import { api } from "../api/client";
import { ConfidenceBar } from "../components/ConfidenceBar";
import { StatusBadge } from "../components/StatusBadge";

const statuses = ["All", "Completed", "Processing", "Review", "Failed", "Delivered"];
const formats = ["All", "PTC_DB", "CSV", "XML", "EDI", "JSON", "XLSX"];

export default function Executions() {
  const [expanded, setExpanded] = useState<string | null>(null);
  const [tab, setTab] = useState("Mappings");
  const [statusFilter, setStatusFilter] = useState("All");
  const [formatFilter, setFormatFilter] = useState("All");
  const [search, setSearch] = useState("");
  const { data } = useQuery({ queryKey: ["executions"], queryFn: () => getExecutions() });
  const { data: logs } = useQuery({ queryKey: ["logs", expanded], queryFn: () => getExecutionLogs(expanded!), enabled: !!expanded });
  const { data: preview } = useQuery({ queryKey: ["preview", expanded], queryFn: async () => (await api.get(`/output/${expanded}/preview`)).data, enabled: !!expanded && tab === "Output Preview", retry: false });
  const items = useMemo(() => (data?.items || []).filter((e: any) => {
    const statusOk = statusFilter === "All" || String(e.status).toLowerCase().includes(statusFilter.toLowerCase().replace("review", "manual_review"));
    const formatOk = formatFilter === "All" || String(e.source_format).toLowerCase() === formatFilter.toLowerCase();
    const searchOk = !search || String(e.file_name || "").toLowerCase().includes(search.toLowerCase());
    return statusOk && formatOk && searchOk;
  }), [data, statusFilter, formatFilter, search]);

  return <div className="space-y-5"><h1 className="text-3xl font-black">Executions</h1>
    <div className="card space-y-4 p-4"><div className="flex flex-wrap gap-2">{statuses.map((s) => <button key={s} onClick={() => setStatusFilter(s)} className={statusFilter === s ? "btn-primary py-2" : "btn-ghost py-2"}>{s}</button>)}</div><div className="flex flex-wrap gap-2">{formats.map((f) => <button key={f} onClick={() => setFormatFilter(f)} className={formatFilter === f ? "btn-primary py-2" : "btn-ghost py-2"}>{f}</button>)}<input className="input-dark ml-auto" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search filename" /></div></div>
    <div className="card overflow-hidden p-4"><table className="w-full text-sm"><tbody>{items.map((e: any) => <tr key={e.id} className="table-row cursor-pointer border-b border-line" onClick={() => { setExpanded(expanded === e.id ? null : e.id); setTab("Mappings"); }}><td className="p-3">{e.id}</td><td>{e.file_name}</td><td>{e.source_format} → {e.target_format || "csv"}</td><td><StatusBadge status={e.status} /></td><td>{e.records_processed}/{e.records_total}</td><td>{e.duration_seconds ? `${e.duration_seconds}s` : "—"}</td></tr>)}</tbody></table></div>
    {expanded && <div className="card p-5"><div className="mb-4 flex gap-2">{["Mappings", "Validation", "Logs", "Output Preview"].map((name) => <button key={name} onClick={() => setTab(name)} className={tab === name ? "btn-primary py-2" : "btn-ghost py-2"}>{name}</button>)}</div>{tab === "Mappings" && <table className="w-full text-sm"><tbody><tr className="table-row"><td className="p-3">Source Field</td><td>→</td><td>Target Field</td><td>Confidence</td><td>Rule</td><td>Status</td></tr><tr className="table-row"><td className="p-3">standard defaults</td><td>→</td><td>standard_output_csv</td><td><ConfidenceBar value={1} /></td><td>default/direct/date_format</td><td>Approved</td></tr></tbody></table>}{tab === "Validation" && <div className="text-muted">Validation details appear here after output generation. records_checked: 0 · records_failed: 0</div>}{tab === "Logs" && <div className="space-y-2">{(logs?.items || []).map((log: any, index: number) => <div key={index} className="rounded-lg bg-panel p-3 text-sm"><span className="text-muted">{log.timestamp}</span> <b className="text-info">{log.event}</b><pre className="mt-2 overflow-auto text-xs text-muted">{JSON.stringify(log.details, null, 2)}</pre></div>)}</div>}{tab === "Output Preview" && <pre className="overflow-auto rounded-lg bg-panel p-4 text-xs">{JSON.stringify(preview?.records || [], null, 2)}</pre>}</div>}
  </div>;
}
