import { useQuery } from "@tanstack/react-query";
import { AlertCircle, CheckCircle2, Clock, Download, UploadCloud } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getDailyStats, getStats } from "../api/admin";
import { getExecutions } from "../api/executions";
import { StatCard } from "../components/StatCard";
import { StatusBadge } from "../components/StatusBadge";

const formatIcons: Record<string, string> = { ptc_db: "🗄️", csv: "📊", xml: "📋", edi: "📦", json: "{ }", xlsx: "📘" };
const statusColors: Record<string, string> = { completed: "#00D4AA", processing: "#4FC3F7", manual_review: "#FFB547", failed: "#FF6B6B", delivered: "#6C63FF" };

export default function Dashboard() {
  const navigate = useNavigate();
  const { data: stats } = useQuery({ queryKey: ["stats"], queryFn: getStats, refetchInterval: 10000 });
  const { data: daily } = useQuery({ queryKey: ["daily"], queryFn: getDailyStats, refetchInterval: 10000 });
  const { data: executions } = useQuery({ queryKey: ["executions", 20], queryFn: () => getExecutions({ limit: "20" }), refetchInterval: 10000 });
  const items = executions?.items || [];
  const statusData = Object.values(items.reduce((acc: Record<string, { name: string; value: number }>, row: any) => {
    const key = row.status || "unknown";
    acc[key] = { name: key, value: (acc[key]?.value || 0) + 1 };
    return acc;
  }, {}));
  const total = (statusData as any[]).reduce((sum, item) => sum + item.value, 0);
  const rate = Number(stats?.auto_approval_rate || 0);

  return (
    <div className="space-y-6">
      <div><h1 className="text-3xl font-black">Dashboard</h1><p className="text-muted">Live transformation health and activity.</p></div>
      <div className="grid grid-cols-4 gap-4">
        <StatCard label="Files Today" value={stats?.completed_today || 0} sub={`${stats?.total_executions || 0} files all time`} icon={<UploadCloud />} accent="#4FC3F7" onClick={() => navigate("/executions")} />
        <StatCard label="Auto-Approval Rate" value={`${rate}%`} sub="Goal: >85%" icon={<CheckCircle2 />} accent={rate > 85 ? "#00D4AA" : rate >= 70 ? "#FFB547" : "#FF6B6B"} />
        <StatCard label="Manual Review Queue" value={stats?.manual_review_count || 0} sub="Click to review" icon={<AlertCircle />} accent="#FFB547" onClick={() => navigate("/review")} />
        <StatCard label="Avg Transform Time" value={`${stats?.avg_transform_seconds || 0}s`} sub="Per file" icon={<Clock />} accent="#6C63FF" />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="card p-5"><h2 className="mb-4 font-bold">Files Processed Last 7 Days</h2><ResponsiveContainer height={280}><BarChart data={daily?.items || []}><XAxis dataKey="date" stroke="#8B92B8" /><YAxis stroke="#8B92B8" allowDecimals={false} /><Tooltip contentStyle={{ background: "#1E2235", border: "1px solid #2D3154" }} /><Bar dataKey="count" fill="#6C63FF" radius={[8, 8, 0, 0]} /></BarChart></ResponsiveContainer></div>
        <div className="card relative p-5"><h2 className="mb-4 font-bold">Status Breakdown</h2><ResponsiveContainer height={280}><PieChart><Pie data={statusData as any[]} dataKey="value" nameKey="name" innerRadius={72} outerRadius={104}>{(statusData as any[]).map((item) => <Cell key={item.name} fill={statusColors[item.name] || "#8B92B8"} />)}</Pie><Tooltip contentStyle={{ background: "#1E2235", border: "1px solid #2D3154" }} /></PieChart></ResponsiveContainer><div className="pointer-events-none absolute inset-x-0 top-[150px] text-center"><div className="text-3xl font-black">{total}</div><div className="text-xs text-muted">total</div></div></div>
      </div>

      <div className="card p-5">
        <h2 className="mb-4 font-bold">Recent Executions</h2>
        {items.length === 0 ? <div className="py-16 text-center"><p className="text-xl font-bold">No files processed yet</p><button className="btn-primary mt-4" onClick={() => navigate("/upload")}>Upload your first file</button></div> : (
          <table className="w-full overflow-hidden rounded-xl text-sm"><tbody>{items.map((e: any) => <tr className="table-row border-b border-line" key={e.id}><td className="p-3"><span className="mr-2">{formatIcons[e.source_format] || "📄"}</span>{e.file_name || e.id}</td><td>{e.source_format || "?"} <span className="text-accent">→</span> {e.target_format || "csv"}</td><td><StatusBadge status={e.status} /></td><td>{e.records_processed}/{e.records_total}</td><td>{e.duration_seconds ? `${e.duration_seconds}s` : "—"}</td><td>{e.status === "manual_review" ? <button onClick={() => navigate("/review")} className="btn-ghost py-1">Review</button> : <a className="btn-ghost inline-flex items-center gap-2 py-1" href={`http://127.0.0.1:8000/api/v1/output/${e.id}/download`}><Download size={14} />Download</a>}</td></tr>)}</tbody></table>
        )}
      </div>
    </div>
  );
}
