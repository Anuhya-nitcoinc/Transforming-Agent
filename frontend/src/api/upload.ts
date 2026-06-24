import { api } from "./client";

export async function uploadSourceFile(file: File) {
  const form = new FormData();
  form.append("file", file);
  return (await api.post("/intake/upload", form, { headers: { "Content-Type": "multipart/form-data" } })).data;
}

export async function detectPreview(file: File) {
  const form = new FormData();
  form.append("file", file);
  return (await api.post("/detect-preview", form, { headers: { "Content-Type": "multipart/form-data" } })).data;
}

export async function getExecutionStatus(executionId: string) {
  return (await api.get(`/detect/${executionId}`)).data;
}

export async function detectServerFile(filePath: string) {
  return (await api.post("/detect", { file_path: filePath })).data;
}
