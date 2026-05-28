import client from "./client";

export interface PlanItem {
  id: number;
  project_id: number;
  name: string;
  description: string | null;
  case_ids: number[];
  retry_count: number;
  cron_expression: string | null;
  setup_case_id: number | null;
  created_by: number;
  updated_by: number;
  created_at: string;
  updated_at: string;
}

export interface PlanCreate {
  name: string;
  description?: string | null;
  case_ids?: number[];
  retry_count?: number;
  cron_expression?: string | null;
  setup_case_id?: number | null;
}

export interface PlanUpdate {
  name?: string | null;
  description?: string | null;
  case_ids?: number[] | null;
  retry_count?: number | null;
  cron_expression?: string | null;
  setup_case_id?: number | null;
}

export async function listPlans(projectId: number): Promise<PlanItem[]> {
  return client.get(`/projects/${projectId}/plans`);
}

export async function getPlan(projectId: number, planId: number): Promise<PlanItem> {
  return client.get(`/projects/${projectId}/plans/${planId}`);
}

export async function createPlan(
  projectId: number, data: PlanCreate
): Promise<PlanItem> {
  return client.post(`/projects/${projectId}/plans`, data);
}

export async function updatePlan(
  projectId: number, planId: number, data: PlanUpdate
): Promise<PlanItem> {
  return client.put(`/projects/${projectId}/plans/${planId}`, data);
}

export async function deletePlan(
  projectId: number, planId: number
): Promise<void> {
  await client.delete(`/projects/${projectId}/plans/${planId}`);
}

export async function executePlan(
  projectId: number, planId: number
): Promise<{ execution_id: number; message: string }> {
  return client.post(`/projects/${projectId}/plans/${planId}/execute`);
}
