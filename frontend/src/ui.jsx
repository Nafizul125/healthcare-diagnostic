import { useState } from "react";
import { api, useApi } from "./api";

export const Error_ = ({ text }) => text ? <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{text}</p> : null;

/** Run a POST, show failures, and always refresh so stale screens correct themselves. */
export function useAction(after) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const run = async (path, body = {}) => {
    setBusy(true); setError("");
    try { await api(path, body); return true; }
    catch (e) { setError(e.message); return false; }
    finally { await after?.(); setBusy(false); }
  };
  return { run, busy, error };
}

export function PatientPicker({ value, onChange }) {
  const [q, setQ] = useState("");
  const { data } = useApi(`/patients/?search=${encodeURIComponent(q)}`);
  return (
    <div className="row">
      <input placeholder="Search name or phone" value={q} onChange={(e) => { setQ(e.target.value); onChange(""); }} />
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Select patient</option>
        {data?.map((p) => <option key={p.id} value={p.id}>{p.full_name} ({p.code})</option>)}
      </select>
    </div>
  );
}
