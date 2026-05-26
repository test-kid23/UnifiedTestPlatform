import client from "./client";

export interface DataFileItem {
  id: number;
  project_id: number;
  name: string;
  type: string;
  content: string;
  created_by: number;
  created_at: string;
  updated_at: string;
}

export interface DataFileCreate { name: string; type: string; content?: string }
export interface DataFileUpdate { name?: string | null; content?: string | null }

export async function listDataFiles(projectId: number): Promise<DataFileItem[]> {
  return client.get(`/projects/${projectId}/data-files`);
}
export async function createDataFile(projectId: number, data: DataFileCreate): Promise<DataFileItem> {
  return client.post(`/projects/${projectId}/data-files`, data);
}
export async function updateDataFile(projectId: number, id: number, data: DataFileUpdate): Promise<DataFileItem> {
  return client.put(`/projects/${projectId}/data-files/${id}`, data);
}
export async function deleteDataFile(projectId: number, id: number): Promise<void> {
  await client.delete(`/projects/${projectId}/data-files/${id}`);
}
