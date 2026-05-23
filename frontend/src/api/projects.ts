import client from "./client";

export interface ProjectResponse {
  id: number;
  name: string;
  description: string | null;
  owner_id: number;
  created_at: string;
  updated_at: string;
}

export async function listProjects(): Promise<ProjectResponse[]> {
  return client.get("/projects");
}

export async function createProject(data: { name: string; description?: string }): Promise<ProjectResponse> {
  return client.post("/projects", data);
}

export async function getProject(projectId: number): Promise<ProjectResponse> {
  return client.get(`/projects/${projectId}`);
}
