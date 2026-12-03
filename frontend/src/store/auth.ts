import { create } from "zustand";

import type { CurrentUser } from "../api/types";

interface AuthState {
  token: string | null;
  user: CurrentUser | null;
  setSession: (token: string, user: CurrentUser) => void;
  setUser: (user: CurrentUser) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: localStorage.getItem("unifieddesk_access_token"),
  user: null,
  setSession: (token, user) => {
    localStorage.setItem("unifieddesk_access_token", token);
    set({ token, user });
  },
  setUser: (user) => set({ user }),
  logout: () => {
    localStorage.removeItem("unifieddesk_access_token");
    set({ token: null, user: null });
  }
}));
