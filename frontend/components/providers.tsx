"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type User = { id: string; organization_id: string; full_name: string; email: string };
type AuthContextValue = {
  accessToken: string | null;
  user: User | null;
  ready: boolean;
  error: string | null;
  login: (data: { organization_code: string; email: string; password: string }) => Promise<void>;
  register: (data: { organization_name: string; organization_code: string; full_name: string; email: string; password: string }) => Promise<void>;
  logout: (all?: boolean) => Promise<void>;
  api: <T>(path: string, init?: RequestInit) => Promise<T>;
};
const AuthContext = createContext<AuthContextValue | null>(null);

function csrfCookie() {
  if (typeof document === "undefined") return "";
  return document.cookie.split(";").map((part) => part.trim()).find((part) => part.startsWith("rizz_csrf="))?.slice("rizz_csrf=".length) ?? "";
}

export function Providers({ children }: { children: React.ReactNode }) {
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const acceptSession = useCallback((session: { access_token: string; user: User }) => {
    setAccessToken(session.access_token);
    setUser(session.user);
  }, []);

  const refresh = useCallback(async (): Promise<string | null> => {
    const csrf = csrfCookie();
    if (!csrf) return null;
    try {
      const response = await fetch(`${API_URL}/api/auth/refresh`, {
        method: "POST", credentials: "include", headers: { "X-CSRF-Token": csrf },
      });
      if (!response.ok) return null;
      const session = await response.json();
      acceptSession(session);
      return session.access_token as string;
    } catch {
      return null;
    }
  }, [acceptSession]);

  useEffect(() => {
    let active = true;
    const csrf = csrfCookie();
    const restored = csrf
      ? fetch(`${API_URL}/api/auth/refresh`, { method: "POST", credentials: "include", headers: { "X-CSRF-Token": csrf } })
          .then((response) => response.ok ? response.json() : null)
          .catch(() => null)
      : Promise.resolve(null);
    void restored.then((session) => { if (session && active) acceptSession(session); }).finally(() => { if (active) setReady(true); });
    return () => { active = false; };
  }, [acceptSession]);

  const login = useCallback(async (data: { organization_code: string; email: string; password: string }) => {
    setError(null);
    let response: Response;
    try {
      response = await fetch(`${API_URL}/api/auth/login`, {
        method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
      });
    } catch {
      const message = "Could not reach the sign-in service. Check that the API is running and try again.";
      setError(message);
      throw new Error(message);
    }
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      const message = body.detail ?? "Unable to sign in. Check your details and try again.";
      setError(message);
      throw new Error(message);
    }
    acceptSession(await response.json());
    setReady(true);
  }, [acceptSession]);

  const register = useCallback(async (data: { organization_name: string; organization_code: string; full_name: string; email: string; password: string }) => {
    setError(null);
    let response: Response;
    try {
      response = await fetch(`${API_URL}/api/auth/register`, {
        method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
      });
    } catch {
      const message = "Could not reach the account service. Check that the API is running and try again.";
      setError(message);
      throw new Error(message);
    }
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      const detail = body.detail;
      const message = typeof detail === "string" ? detail : "Unable to create your account. Check the details and try again.";
      setError(message);
      throw new Error(message);
    }
    acceptSession(await response.json());
    setReady(true);
  }, [acceptSession]);

  const logout = useCallback(async (all = false) => {
    try {
      await fetch(`${API_URL}/api/auth/${all ? "logout-all" : "logout"}`, {
        method: "POST", credentials: "include",
        headers: { "Authorization": `Bearer ${accessToken ?? ""}`, "X-CSRF-Token": csrfCookie() },
      });
    } finally {
      setAccessToken(null);
      setUser(null);
    }
  }, [accessToken]);

  const api = useCallback(async <T,>(path: string, init: RequestInit = {}): Promise<T> => {
    const send = (token: string | null) => {
      const headers = new Headers(init.headers);
      if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
      if (token) headers.set("Authorization", `Bearer ${token}`);
      return fetch(`${API_URL}${path}`, { ...init, headers });
    };
    let response = await send(accessToken);
    if (response.status === 401) {
      const renewedToken = await refresh();
      if (renewedToken) response = await send(renewedToken);
    }
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.detail ?? `Request failed (${response.status})`);
    }
    if (response.status === 204) return undefined as T;
    if (response.headers.get("content-type")?.includes("text/")) return await response.text() as T;
    if (response.headers.get("content-type")?.includes("application/pdf") || response.headers.get("content-type")?.includes("officedocument")) return await response.blob() as T;
    return response.json();
  }, [accessToken, refresh]);

  const value = useMemo(() => ({ accessToken, user, ready, error, login, register, logout, api }), [accessToken, user, ready, error, login, register, logout, api]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside Providers");
  return context;
}
