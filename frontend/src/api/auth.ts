import client from "./client";

export interface User {
  id: number;
  username: string;
  email: string;
  role: string;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export async function login(
  username: string,
  password: string
): Promise<TokenResponse> {
  return client.post("/auth/login", { username, password });
}

export async function register(
  username: string,
  email: string,
  password: string
): Promise<TokenResponse> {
  return client.post("/auth/register", { username, email, password });
}

export async function getMe(): Promise<User> {
  return client.get("/auth/me");
}

export async function logout(): Promise<void> {
  await client.post("/auth/logout");
}
