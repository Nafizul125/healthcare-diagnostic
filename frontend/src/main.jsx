import { useState } from "react";
import { createRoot } from "react-dom/client";
import { login, logout, useApi } from "./api";
import Lab from "./Lab";
import { Notices, Overview, Patients } from "./Other";
import Queue from "./Queue";
import { Error_ } from "./ui";
import "./index.css";

const TABS = [
  ["Overview", Overview, ["ADMIN"]],
  ["Appointments & Queue", Queue],
  ["Lab Reports", Lab],
  ["Patients", Patients, ["ADMIN", "RECEPTIONIST"]],
  ["Messages", Notices, ["PATIENT", "RECEPTIONIST"]],
];

function Login({ done }) {
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError("");
    try { await login(form.username, form.password); done(); }
    catch (err) { setError(err.message); }
    setBusy(false);
  };
  return (
    <form onSubmit={submit} className="card mx-auto mt-20 flex max-w-sm flex-col gap-3">
      <h1 className="text-2xl font-bold text-teal-700">CareFlow Diagnostics</h1>
      {["username", "password"].map((k) => <input key={k} type={k === "password" ? k : "text"} placeholder={k} autoComplete={k} value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} />)}
      <Error_ text={error} />
      <button disabled={busy}>{busy ? "Signing in (the server may take a minute to wake)…" : "Sign in"}</button>
      <p className="text-xs text-slate-500">Demo users: admin, reception, doctor, labtech, pathologist, patient. Password: Demo@12345</p>
    </form>
  );
}

function Shell() {
  const me = useApi("/auth/me/");
  const [tab, setTab] = useState(0);
  if (!me.data) return <div className="p-8"><Error_ text={me.error} />Loading… <button onClick={logout}>Sign out</button></div>;
  const tabs = TABS.filter(([, , roles]) => !roles || roles.includes(me.data.role));
  const [, Page] = tabs[tab];
  return (
    <div className="mx-auto max-w-4xl space-y-4 p-4">
      <header className="row justify-between">
        <h1 className="text-xl font-bold text-teal-700">CareFlow</h1>
        <span className="row text-sm">{me.data.full_name} ({me.data.role}) <button onClick={logout}>Sign out</button></span>
      </header>
      <nav className="row">{tabs.map(([name], i) => <button key={name} aria-current={i === tab} className={i === tab ? "" : "opacity-60"} onClick={() => setTab(i)}>{name}</button>)}</nav>
      <Page me={me.data} />
    </div>
  );
}

function App() {
  const [signedIn, setSignedIn] = useState(!!sessionStorage.getItem("access"));
  return signedIn ? <Shell /> : <Login done={() => setSignedIn(true)} />;
}

createRoot(document.getElementById("root")).render(<App />);
