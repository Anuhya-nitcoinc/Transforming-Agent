import { api } from "./client";
export const approveMapping = async (id: string) => (await api.post(`/mapping/${id}/approve`, { approved_by: "admin" })).data;
export const rejectMapping = async (id: string, correct_target_field: string) => (await api.post(`/mapping/${id}/reject`, { correct_target_field })).data;
