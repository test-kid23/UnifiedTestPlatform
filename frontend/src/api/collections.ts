import client from "./client";

export interface CollectionResponse {
  id: number;
  project_id: number;
  name: string;
  description: string | null;
  case_ids: number[];
  created_by: number;
  created_at: string;
  updated_at: string;
}

export interface CollectionCreate {
  name: string;
  description?: string | null;
  case_ids?: number[];
}

export interface CollectionUpdate {
  name?: string | null;
  description?: string | null;
  case_ids?: number[];
}

export async function listCollections(projectId: number): Promise<CollectionResponse[]> {
  return client.get(`/projects/${projectId}/collections`);
}

export async function createCollection(
  projectId: number, data: CollectionCreate
): Promise<CollectionResponse> {
  return client.post(`/projects/${projectId}/collections`, data);
}

export async function updateCollection(
  projectId: number, id: number, data: CollectionUpdate
): Promise<CollectionResponse> {
  return client.put(`/projects/${projectId}/collections/${id}`, data);
}

export async function deleteCollection(projectId: number, id: number): Promise<void> {
  await client.delete(`/projects/${projectId}/collections/${id}`);
}
