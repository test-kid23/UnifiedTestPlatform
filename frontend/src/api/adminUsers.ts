import client from "./client";

export interface AdminUserItem {
  id: number;
  username: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  projects?: { project_id: number; project_name: string; role: string }[];
}

export interface AdminUsersResult {
  items: AdminUserItem[];
  total: number;
  page: number;
  size: number;
  has_more: boolean;
}

export async function listUsers(params: {
  page?: number;
  size?: number;
  username?: string;
  email?: string;
  role?: string;
  is_active?: boolean;
}): Promise<AdminUsersResult> {
  return client.get("/admin/users", { params });
}

export async function getUser(userId: number): Promise<AdminUserItem> {
  return client.get(`/admin/users/${userId}`);
}

export async function updateUser(
  userId: number,
  data: { role?: string; is_active?: boolean }
): Promise<AdminUserItem> {
  return client.put(`/admin/users/${userId}`, data);
}

export async function resetPassword(
  userId: number,
  newPassword?: string
): Promise<{ new_password: string }> {
  return client.post(`/admin/users/${userId}/reset-password`, newPassword ? { new_password: newPassword } : {});
}
