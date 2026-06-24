import { api } from "./client";
export const getStats = async () => (await api.get("/admin/stats")).data;
export const getDailyStats = async () => (await api.get("/admin/stats/daily")).data;
export const getReviewQueue = async () => (await api.get("/admin/review/queue")).data;
export const getDlq = async () => (await api.get("/admin/dlq")).data;
export const cleanupPlaceholders = async () => (await api.post("/admin/cleanup/placeholders")).data;
export const retryDlq = async (id: string) => (await api.post(`/admin/dlq/${id}/retry`)).data;
export const resolveDlq = async (id: string) => (await api.post(`/admin/dlq/${id}/resolve`)).data;
