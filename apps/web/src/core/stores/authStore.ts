import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { AuthTokenResponse, UserSummary } from "@/core/types/api";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: UserSummary | null;
  setSession: (payload: AuthTokenResponse) => void;
  setUser: (user: UserSummary) => void;
  clearSession: () => void;
}

/** Persisted client session state for authenticated NEXUS.OS API requests. */
export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      setSession: (payload) =>
        set({
          accessToken: payload.access_token,
          refreshToken: payload.refresh_token,
          user: payload.user,
        }),
      setUser: (user) => set({ user }),
      clearSession: () =>
        set({ accessToken: null, refreshToken: null, user: null }),
    }),
    {
      name: "nexus-os-auth",
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
      }),
    },
  ),
);
