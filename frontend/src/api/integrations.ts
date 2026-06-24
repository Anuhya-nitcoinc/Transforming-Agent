import { api } from "./client";
export const getIntegrations = async () => (await api.get("/admin/integrations")).data;
export const createIntegration = async (payload: unknown) => (await api.post("/admin/integrations", payload)).data;
