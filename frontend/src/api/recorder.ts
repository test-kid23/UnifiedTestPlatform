import client from "./client";

export interface RecorderStartRequest {
  url: string;
}

export interface RecorderStopResponse {
  steps: Array<{
    action: string;
    selector: string;
    value: string;
    index?: number;
  }>;
  yaml_content: string | null;
  created_case_id: number | null;
}

export interface RecorderStatusResponse {
  is_recording: boolean;
  steps_count: number;
  recorded_steps: Array<Record<string, unknown>>;
}

export async function startRecording(
  projectId: number,
  url: string
): Promise<{ target_url: string; message: string }> {
  return client.post(`/projects/${projectId}/recorder/start`, { url });
}

export async function stopRecording(
  projectId: number,
  saveAsCase = false,
  caseName?: string
): Promise<RecorderStopResponse> {
  const params = new URLSearchParams();
  if (saveAsCase) params.set("save_as_case", "true");
  if (caseName) params.set("case_name", caseName);
  const qs = params.toString();
  const path = `/projects/${projectId}/recorder/stop`;
  return client.post(qs ? `${path}?${qs}` : path);
}

export async function getRecorderStatus(
  projectId: number
): Promise<RecorderStatusResponse> {
  return client.get(`/projects/${projectId}/recorder/status`);
}
