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
  logout: () => void;
  checkAuth: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: localStorage.getItem("token"),
  isAuthenticated: !!localStorage.getItem("token"),
  loading: false,

  login: async (username, password) => {
    set({ loading: true });
    try {
      const res = await authApi.login(username, password);
      localStorage.setItem("token", res.access_token);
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
      localStorage.setItem("token", res.access_token);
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

  logout: () => {
    localStorage.removeItem("token");
    set({ user: null, token: null, isAuthenticated: false });
  },

  checkAuth: async () => {
    const token = localStorage.getItem("token");
    if (!token) {
      set({ isAuthenticated: false });
      return;
    }
    try {
      const user = await authApi.getMe();
      set({ user, isAuthenticated: true, token });
    } catch {
      localStorage.removeItem("token");
      set({ user: null, token: null, isAuthenticated: false });
    }
  },
}));
