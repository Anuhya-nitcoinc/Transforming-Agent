import { useQuery } from "@tanstack/react-query";
import { getExecutionStatus } from "../api/upload";

const terminal = new Set(["completed", "delivered", "failed", "validation_failed", "delivery_failed"]);

export function useExecutionPolling(executionId?: string) {
  return useQuery({
    queryKey: ["execution-status", executionId],
    queryFn: () => getExecutionStatus(executionId!),
    enabled: Boolean(executionId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status && terminal.has(status) ? false : 2000;
    },
  });
}
