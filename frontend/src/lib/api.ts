// Tiny API client. The ACCESS token lives only in memory (a JS variable): XSS can't read localStorage
// because we never put it there. The REFRESH token is an httpOnly cookie the browser handles.
import type { User } from "./types";

export const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

let accessToken: string | null = null;
export const setToken = (t: string | null) => { accessToken = t; };
export const getToken = () => accessToken;

// "Bring your own key": a reader may paste their own free Gemini key. It stays in this browser only (never stored on
// our server) and is sent with each AI request, so their papers use their own limits instead of the shared quota.
const OWN_KEY = "sn-gkey";
export const getOwnKey = () => { try { return localStorage.getItem(OWN_KEY) || ""; } catch { return ""; } };
export const setOwnKey = (k: string) => { try { if (k) localStorage.setItem(OWN_KEY, k); else localStorage.removeItem(OWN_KEY); } catch {} };

export class ApiError extends Error {
  constructor(public status: number, public code: string, public detail?: unknown) { super(code); }
}

async function raw(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  headers.set("X-Requested-With", "samajh");           // backend CSRF check for cookie routes
  const own = getOwnKey();
  if (own && path.startsWith("/documents") && !headers.has("X-Gemini-Key")) headers.set("X-Gemini-Key", own);   // reader's own key: only AI routes need it
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  return fetch(API + path, { ...init, headers, credentials: "include" });
}

let refreshing: Promise<AuthOut | null> | null = null;
/** One refresh at a time: if 5 requests fail together they all wait for the same refresh call. */
export function refresh(): Promise<AuthOut | null> {
  refreshing ||= (async () => {
    try {
      const r = await raw("/auth/refresh", { method: "POST" });
      if (!r.ok) { setToken(null); return null; }
      const d: AuthOut = await r.json();
      setToken(d.access_token);
      return d;
    } catch { return null; } finally { refreshing = null; }
  })();
  return refreshing;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  let r: Response;
  try {
    r = await raw(path, init);
    if (r.status === 401 && !path.startsWith("/auth/") && (await refresh())) r = await raw(path, init); // retry once
  } catch { throw new ApiError(0, "network"); }      // offline / server down: fetch itself failed
  if (r.status === 204) return undefined as T;
  const body = await r.json().catch(() => ({}));
  if (!r.ok) {
    const d = body?.detail;
    throw new ApiError(r.status, typeof d === "string" ? d : d?.code || "error", d);
  }
  return body as T;
}

export type AuthOut = { access_token: string; expires_in: number; user: User };
