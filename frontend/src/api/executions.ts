import client from "./client";

export interface ExecutionItem {
  id: number;
  project_id: number;
  plan_id: number | null;
  status: string;
  total_cases: number;
  passed_cases: number;
  failed_cases: number;
  broken_cases: number;
  duration_ms: number;
  triggered_by: number;
  trigger_type: string;
  created_at: string;
}

export async function listExecutions(projectId: number): Promise<ExecutionItem[]> {
  return client.get(`/projects/${projectId}/executions`);
}
