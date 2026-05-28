import client from "./client";

// ─── Types ───────────────────────────────────────────────

export interface CaseResponse {
  id: number;
  project_id: number;
  name: string;
  type: string;
  description: string | null;
  yaml_content: string | null;
  tags: string | null;
  tag_names: string[];
  version: number;
  is_latest: boolean;
  created_by: number;
  updated_by: number;
  created_by_username?: string;
  created_at: string;
  updated_at: string;
}

export interface CaseCreate {
  name: string;
  type: string;
  description?: string | null;
  yaml_content?: string | null;
  tags?: string | null;
}

export interface CaseUpdate {
  name?: string | null;
  description?: string | null;
  yaml_content?: string | null;
  tags?: string | null;
}

export interface CaseListParams {
  type?: string;
  tag?: string;
  search?: string;
  page?: number;
  size?: number;
}

export interface PaginatedCasesResponse {
  items: CaseResponse[];
  total: number;
  page: number;
  size: number;
  has_more: boolean;
}

export interface CaseVersionResponse {
  id: number;
  case_id: number;
  version: number;
  name: string;
  type: string;
  description: string | null;
  yaml_content: string | null;
  tags: string | null;
  created_by: number;
  created_at: string;
}

// ─── API Functions ───────────────────────────────────────

export async function listCases(
  projectId: number,
  params: CaseListParams = {}
): Promise<PaginatedCasesResponse> {
  return client.get(`/projects/${projectId}/cases`, {
    params: {
      page: params.page ?? 1,
      size: params.size ?? 20,
      ...(params.type && { type: params.type }),
      ...(params.tag && { tag: params.tag }),
      ...(params.search && { search: params.search }),
    },
  });
}

export async function getCase(
  projectId: number,
  caseId: number
): Promise<CaseResponse> {
  return client.get(`/projects/${projectId}/cases/${caseId}`);
}

export async function createCase(
  projectId: number,
  data: CaseCreate
): Promise<CaseResponse> {
  return client.post(`/projects/${projectId}/cases`, data);
}

export async function updateCase(
  projectId: number,
  caseId: number,
  data: CaseUpdate
): Promise<CaseResponse> {
  return client.put(`/projects/${projectId}/cases/${caseId}`, data);
}

export async function deleteCase(
  projectId: number,
  caseId: number
): Promise<void> {
  await client.delete(`/projects/${projectId}/cases/${caseId}`);
}

export async function getCaseVersions(
  projectId: number,
  caseId: number
): Promise<CaseVersionResponse[]> {
  return client.get(`/projects/${projectId}/cases/${caseId}/versions`);
}

export async function getCaseVersion(
  projectId: number,
  caseId: number,
  version: number
): Promise<CaseVersionResponse> {
  return client.get(`/projects/${projectId}/cases/${caseId}/versions/${version}`);
}

// ─── Execution ──────────────────────────────────────────

export interface ExecuteCaseResponse {
  execution_id: number;
  message: string;
}

export async function executeCase(
  projectId: number,
  caseId: number
): Promise<ExecuteCaseResponse> {
  return client.post(`/projects/${projectId}/cases/${caseId}/execute`);
}

export async function getTags(projectId: number): Promise<string[]> {
  return client.get(`/projects/${projectId}/cases/tags`);
}
