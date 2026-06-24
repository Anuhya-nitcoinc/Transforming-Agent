import { api } from "./client";
export const getExecutions = async (params?: Record<string, string>) => (await api.get("/admin/executions", { params })).data;
export const getExecution = async (id: string) => (await api.get(`/admin/executions/${id}`)).data;
export const getExecutionLogs = async (id: string) => (await api.get(`/admin/executions/${id}/logs`)).data;
