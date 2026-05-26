import client from "./client";

export interface AuditLogItem {
  id: number;
  user_id: number;
  project_id: number;
  action: string;
  resource_type: string;
  resource_id: number | null;
  detail: string | null;
  created_at: string;
}

export interface PaginatedAuditLogs {
  items: AuditLogItem[];
  total: number;
  page: number;
  size: number;
  has_more: boolean;
}

export async function listAuditLogs(
  projectId: number,
  params: { resource_type?: string; action?: string; page?: number; size?: number } = {}
): Promise<PaginatedAuditLogs> {
  return client.get(`/projects/${projectId}/audit-logs`, { params });
}
