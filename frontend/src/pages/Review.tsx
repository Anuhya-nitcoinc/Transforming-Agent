import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2 } from "lucide-react";
import { useMemo, useState } from "react";
import { getReviewQueue } from "../api/admin";
import { approveMapping, rejectMapping } from "../api/mappings";

function confidenceColor(value = 0) {
  return value >= 0.85 ? "#00D4AA" : value >= 0.7 ? "#FFB547" : "#FF6B6B";
}

export default function Review() {
  const qc = useQueryClient();
  const [correction, setCorrection] = useState<Record<string, string>>({});
  const { data } = useQuery({ queryKey: ["review"], queryFn: getReviewQueue, refetchInterval: 30000 });
  const mappings = useMemo(() => (data?.items || []).filter((m: any) => !String(m.source_field).startsWith("kb_source_") && !String(m.target_field).startsWith("kb_target_")), [data]);
  const approve = useMutation({ mutationFn: approveMapping, onSuccess: () => qc.invalidateQueries({ queryKey: ["review"] }) });
  const reject = useMutation({ mutationFn: ({ id, value }: any) => rejectMapping(id, value), onSuccess: () => qc.invalidateQueries({ queryKey: ["review"] }) });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between"><div><h1 className="text-3xl font-black">Manual Review</h1><p className="text-muted">{mappings.length} mappings pending approval</p></div><button className="btn-primary" onClick={() => mappings.filter((m: any) => (m.confidence || 0) >= 0.7).forEach((m: any) => approve.mutate(m.id))}>Approve All Above 70%</button></div>
      {mappings.length === 0 ? <div className="card py-20 text-center"><CheckCircle2 className="mx-auto text-success" size={56} /><h2 className="mt-4 text-2xl font-black">All mappings approved - no review needed</h2><p className="mt-2 text-muted">New low-confidence mappings will appear here automatically.</p></div> : (
        <div className="card p-5"><div className="mb-4 flex items-center justify-between rounded-xl bg-panel p-4"><div><b>Pending mapping group</b><p className="text-sm text-muted">{mappings.length} fields need review</p></div><button className="btn-ghost" onClick={() => mappings.forEach((m: any) => approve.mutate(m.id))}>Approve All in Group</button></div>
          <div className="space-y-3">{mappings.map((m: any) => <div className="rounded-xl border border-line bg-card p-4" key={m.id}><div className="grid grid-cols-[1fr_110px_1fr] items-center gap-4"><div><b>{m.source_field}</b><p className="text-sm text-muted">Sample values unavailable</p></div><div className="text-center"><div className="mx-auto grid h-16 w-16 place-items-center rounded-full border-4 font-black" style={{ borderColor: confidenceColor(m.confidence), color: confidenceColor(m.confidence) }}>{Math.round((m.confidence || 0) * 100)}%</div><div className="mt-2 text-accent">→</div></div><div><b>{m.target_field}</b><p className="text-sm text-muted">Expected target type</p></div></div><p className="mt-3 text-sm italic text-muted">AI reasoning: schema/default mapping confidence requires review.</p><div className="mt-4 flex gap-2"><button className="rounded-lg bg-[#003D35] px-3 py-2 font-bold text-success" onClick={() => approve.mutate(m.id)}>✓ Approve</button><input className="input-dark flex-1" placeholder="Or type correct target field" onChange={(e) => setCorrection({ ...correction, [m.id]: e.target.value })} /><button className="rounded-lg bg-[#3D1A1A] px-3 py-2 font-bold text-danger" onClick={() => reject.mutate({ id: m.id, value: correction[m.id] })}>✕ Reject</button></div></div>)}</div>
        </div>
      )}
    </div>
  );
}
