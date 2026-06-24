import { useQuery } from "@tanstack/react-query";
import { Sidebar } from "./Sidebar";
import { getStats } from "../api/admin";

export function Layout({ children }: { children: React.ReactNode }) {
  const { data } = useQuery({ queryKey: ["stats"], queryFn: getStats, refetchInterval: 30000 });
  return (
    <div className="flex bg-bg text-text">
      <Sidebar reviewCount={data?.manual_review_count || 0} dlqCount={data?.dlq_count || 0} />
      <main className="min-h-screen flex-1 p-6">{children}</main>
    </div>
  );
}
