"use client";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, refresh, setToken, type AuthOut } from "./api";
import type { User } from "./types";

type Ctx = {
  user: User | null; ready: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (email: string, name: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
};
const AuthCtx = createContext<Ctx>(null as unknown as Ctx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  // On first load the access token (memory only) is gone, so ask the server to swap the refresh cookie for a new one.
  useEffect(() => {
    let had = false;
    try { had = localStorage.getItem("sn-s") === "1"; } catch {}
    if (!had) { setReady(true); return; }                 // never logged in here: skip the call
    refresh().then((d) => {
      setUser(d?.user ?? null); setReady(true);
      if (!d) { try { localStorage.removeItem("sn-s"); } catch {} }
    });
  }, []);

  const apply = (d: AuthOut) => { setToken(d.access_token); setUser(d.user); try { localStorage.setItem("sn-s", "1"); } catch {} return d.user; };
  const login = useCallback(async (email: string, password: string) =>
    apply(await api<AuthOut>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) })), []);
  const register = useCallback(async (email: string, name: string, password: string) =>
    apply(await api<AuthOut>("/auth/register", { method: "POST", body: JSON.stringify({ email, name, password }) })), []);
  const logout = useCallback(async () => {
    // Offline or server down: still log out on this device instead of crashing the page.
    try { await api("/auth/logout", { method: "POST" }); } catch {} finally { setToken(null); setUser(null); try { localStorage.removeItem("sn-s"); } catch {} }
  }, []);

  return <AuthCtx.Provider value={{ user, ready, login, register, logout }}>{children}</AuthCtx.Provider>;
}
export const useAuth = () => useContext(AuthCtx);
