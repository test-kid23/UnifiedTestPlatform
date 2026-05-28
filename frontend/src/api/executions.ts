import client from "./client";

export interface ExecutionItem {
  id: number;
  project_id: number;
  plan_id: number | null;
  case_id: number | null;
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

export interface CaseStep {
  order: number;
  type: string;
  status: string;
  duration_ms: number;
  message: string;
  request: {
    method: string;
    url: string;
    headers: Record<string, string>;
    params?: Record<string, string>;
    json?: unknown;
    data?: unknown;
  } | null;
  response: {
    status_code: number;
    headers: Record<string, string>;
    body: unknown;
    elapsed_ms: number;
  } | null;
  validations: Array<{
    type: string;
    expected: unknown;
    actual: unknown;
    passed: boolean;
    message: string;
  }> | null;
  extractions: Record<string, unknown> | null;
}

export interface CaseResult {
  case_id: number;
  case_name: string;
  status: string;
  duration_ms: number;
  summary: Record<string, number>;
  steps: CaseStep[];
  error?: string;
}

export interface ExecutionDetail {
  id: number;
  project_id: number;
  plan_id: number | null;
  case_id: number | null;
  status: string;
  total_cases: number;
  passed_cases: number;
  failed_cases: number;
  broken_cases: number;
  duration_ms: number;
  triggered_by: number;
  trigger_type: string;
  created_at: string;
  cases: CaseResult[];
}

export async function listExecutions(projectId: number, limit: number = 200): Promise<ExecutionItem[]> {
  return client.get(`/projects/${projectId}/executions`, { params: { limit } });
}

export async function getExecutionDetail(projectId: number, executionId: number): Promise<ExecutionDetail> {
  return client.get(`/projects/${projectId}/executions/${executionId}`);
}
