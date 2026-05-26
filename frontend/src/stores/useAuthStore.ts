import { create } from "zustand";
import type { User } from "../api/auth";
import * as authApi from "../api/auth";

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: localStorage.getItem("token"),  // backward compat
  isAuthenticated: false,
  loading: false,

  login: async (username, password) => {
    set({ loading: true });
    try {
      const res = await authApi.login(username, password);
      // Token is now set via httpOnly cookie; keep token in state for WebSocket URLs
      set({
        user: res.user,
        token: res.access_token,
        isAuthenticated: true,
        loading: false,
      });
    } catch {
      set({ loading: false });
      throw new Error("Login failed");
    }
  },

  register: async (username, email, password) => {
    set({ loading: true });
    try {
      const res = await authApi.register(username, email, password);
      set({
        user: res.user,
        token: res.access_token,
        isAuthenticated: true,
        loading: false,
      });
    } catch {
      set({ loading: false });
      throw new Error("Registration failed");
    }
  },

  logout: async () => {
    try {
      await authApi.logout();
    } catch {
      // ignore errors during logout
    }
    localStorage.removeItem("token");
    set({ user: null, token: null, isAuthenticated: false });
  },

  checkAuth: async () => {
    try {
      const user = await authApi.getMe();
      set({ user, isAuthenticated: true });
    } catch {
      localStorage.removeItem("token");
      set({ user: null, token: null, isAuthenticated: false });
    }
  },
}));