import client from "./client";

export interface EnvVarItem {
  id: number;
  project_id: number;
  key: string;
  value: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface EnvVarCreate {
  key: string;
  value: string;
  description?: string | null;
}

export interface EnvVarUpdate {
  key?: string | null;
  value?: string | null;
  description?: string | null;
}

export async function listEnvVars(projectId: number): Promise<EnvVarItem[]> {
  return client.get(`/projects/${projectId}/env-vars`);
}

export async function createEnvVar(
  projectId: number,
  data: EnvVarCreate
): Promise<EnvVarItem> {
  return client.post(`/projects/${projectId}/env-vars`, data);
}

export async function updateEnvVar(
  projectId: number,
  varId: number,
  data: EnvVarUpdate
): Promise<EnvVarItem> {
  return client.put(`/projects/${projectId}/env-vars/${varId}`, data);
}

export async function deleteEnvVar(
  projectId: number,
  varId: number
): Promise<void> {
  await client.delete(`/projects/${projectId}/env-vars/${varId}`);
}
