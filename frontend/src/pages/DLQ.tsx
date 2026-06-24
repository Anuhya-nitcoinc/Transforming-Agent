import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getDlq, resolveDlq, retryDlq } from "../api/admin";

export default function DLQ() {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["dlq"], queryFn: getDlq, refetchInterval: 15000 });
  const items = data?.items ?? [];
  const retry = useMutation({ mutationFn: retryDlq, onSuccess: () => qc.invalidateQueries({ queryKey: ["dlq"] }) });
  const resolve = useMutation({ mutationFn: resolveDlq, onSuccess: () => qc.invalidateQueries({ queryKey: ["dlq"] }) });

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-black">Dead Letter Queue</h1>
          <p className="text-muted">{items.length} unresolved failures</p>
        </div>
        <button className="btn-primary" disabled={items.length === 0} onClick={() => items.forEach((item: any) => retry.mutate(item.id))}>
          Retry all
        </button>
      </div>

      <div className="card overflow-hidden p-5">
        <table className="w-full text-sm">
          <tbody>
            <tr className="table-row">
              <td className="p-3 font-bold">File</td>
              <td className="font-bold">Failure reason</td>
              <td className="font-bold">Retries</td>
              <td className="font-bold">Created</td>
              <td className="font-bold">Next retry</td>
              <td className="font-bold">Actions</td>
            </tr>
            {items.length === 0 ? (
              <tr className="table-row">
                <td className="p-3 text-muted" colSpan={6}>
                  No unresolved DLQ rows.
                </td>
              </tr>
            ) : (
              items.map((item: any) => (
                <tr className="table-row border-t border-line" key={item.id}>
                  <td className="p-3">{item.file_name || item.execution_id || item.id}</td>
                  <td>{item.failure_reason || "Unknown failure"}</td>
                  <td>
                    {item.retry_count || 0}/{item.max_retries || 0}
                  </td>
                  <td>{item.created_at || "-"}</td>
                  <td>{item.next_retry_at || "-"}</td>
                  <td className="space-x-2">
                    <button className="btn-ghost py-1" onClick={() => retry.mutate(item.id)}>
                      Retry
                    </button>
                    <button className="btn-ghost py-1" onClick={() => resolve.mutate(item.id)}>
                      Resolve
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
