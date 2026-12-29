import { useCallback, useEffect, useState } from "react";

const BASE = (import.meta.env.VITE_API_URL || "https://healthcare-api-7xms.onrender.com") + "/api";
const store = sessionStorage;

export const logout = () => { store.clear(); location.reload(); };

export async function api(path, body, retry = true) {
  const token = store.getItem("access");
  const res = await fetch(BASE + path, {
    method: body ? "POST" : "GET",
    headers: { "Content-Type": "application/json", ...(token && { Authorization: `Bearer ${token}` }) },
    body: body && JSON.stringify(body),
  });
  if (res.status === 401 && token && retry) {
    const r = await fetch(BASE + "/auth/refresh/", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh: store.getItem("refresh") }) });
    if (!r.ok) return logout();
    store.setItem("access", (await r.json()).access);
    return api(path, body, false);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(Object.values(data).flat().join(" ") || `Request failed (${res.status})`);
  return data;
}

export async function login(username, password) {
  const t = await api("/auth/login/", { username, password });
  store.setItem("access", t.access);
  store.setItem("refresh", t.refresh);
}

/** Load a resource; optionally poll it so screens stay current. */
export function useApi(path, every) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const reload = useCallback(async () => {
    if (!path) return setData(null);
    try { const d = await api(path); setData(d.results ?? d); setError(""); }
    catch (e) { setError(e.message); }
  }, [path]);
  useEffect(() => {
    setData(null);
    reload();
    if (!every) return;
    const id = setInterval(reload, every);
    return () => clearInterval(id);
  }, [reload, every]);
  return { data, error, reload };
}
