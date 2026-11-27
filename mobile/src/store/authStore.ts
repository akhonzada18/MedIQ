import { create } from "zustand";
import { apiRequest, clearTokens, getAccessToken, saveTokens } from "../api/client";
import { UserMe } from "../types/api";

interface AuthState {
  user: UserMe | null;
  isHydrated: boolean;
  hydrate: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, fullName: string, password: string) => Promise<void>;
  refreshMe: () => Promise<void>;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isHydrated: false,

  hydrate: async () => {
    try {
      const token = await getAccessToken();
      if (!token) {
        set({ user: null, isHydrated: true });
        return;
      }
      const me = await apiRequest<UserMe>("/me/");
      set({ user: me, isHydrated: true });
    } catch {
      await clearTokens();
      set({ user: null, isHydrated: true });
    }
  },

  login: async (email, password) => {
    const tokens = await apiRequest<{ access: string; refresh: string }>(
      "/auth/login/",
      {
        method: "POST",
        skipAuth: true,
        body: JSON.stringify({ email: email.trim().toLowerCase(), password }),
      }
    );
    await saveTokens(tokens.access, tokens.refresh);
    const me = await apiRequest<UserMe>("/me/");
    set({ user: me, isHydrated: true });
  },

  register: async (email, fullName, password) => {
    const data = await apiRequest<{
      user: UserMe;
      access: string;
      refresh: string;
    }>("/auth/register/", {
      method: "POST",
      skipAuth: true,
      body: JSON.stringify({
        email: email.trim().toLowerCase(),
        full_name: fullName.trim(),
        password,
      }),
    });
    await saveTokens(data.access, data.refresh);
    set({ user: data.user, isHydrated: true });
  },

  refreshMe: async () => {
    const me = await apiRequest<UserMe>("/me/");
    set({ user: me });
  },

  logout: async () => {
    await clearTokens();
    set({ user: null });
  },
}));
