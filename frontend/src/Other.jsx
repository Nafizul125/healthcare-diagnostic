import { useState } from "react";
import { useApi } from "./api";
import { Error_, useAction } from "./ui";

export function Patients({ me }) {
  const [q, setQ] = useState("");
  const empty = { full_name: "", phone: "", date_of_birth: "", gender: "F" };
  const [form, setForm] = useState(empty);
  const list = useApi(`/patients/?search=${encodeURIComponent(q)}`);
  const branches = useApi("/branches/");
  const act = useAction(list.reload);
  const input = (key, label, type = "text") => <input type={type} aria-label={label} placeholder={label} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />;
  const save = async () => {
    const ok = await act.run("/patients/", { ...form, registered_branch: me.branch?.id ?? branches.data?.[0]?.id });
    if (ok) setForm(empty);
  };
  return (
    <div className="space-y-4">
      <div className="card row">
        {input("full_name", "Full name")}{input("phone", "Mobile number")}{input("date_of_birth", "Date of birth", "date")}
        <select value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })}><option value="F">Female</option><option value="M">Male</option><option value="O">Other</option></select>
        <button disabled={act.busy} onClick={save}>Register</button>
      </div>
      <Error_ text={act.error || list.error} />
      <input className="w-full" placeholder="Search all branches by name or phone" value={q} onChange={(e) => setQ(e.target.value)} />
      {list.data?.map((p) => <div key={p.id} className="card">{p.code} · <b>{p.full_name}</b> · {p.phone}</div>)}
    </div>
  );
}

export function Overview() {
  const dash = useApi("/dashboard/", 15000);
  const logs = useApi("/audit-logs/", 15000);
  const sum = (o) => Object.entries(o).map(([k, v]) => `${k}: ${v}`).join(", ") || "none";
  return (
    <div className="space-y-4">
      <Error_ text={dash.error || logs.error} />
      <div className="grid gap-4 sm:grid-cols-2">
        {dash.data?.branches.map((b) => (
          <div key={b.id} className="card"><h2 className="font-semibold">{b.name}</h2>
            <p className="text-sm">Appointments today: {sum(b.appointments_today)}</p>
            <p className="text-sm">Pending lab work: {sum(b.pending_lab_orders)}</p></div>
        ))}
      </div>
      <div className="card"><h2 className="font-semibold">Recent activity</h2>
        {logs.data?.map((l) => <p key={l.id} className="border-t border-slate-100 py-1 text-sm">{new Date(l.created_at).toLocaleString()} · <b>{l.actor}</b> · {l.action} · {l.object_type} #{l.object_id}</p>)}
      </div>
    </div>
  );
}

export function Notices() {
  const list = useApi("/notifications/", 10000);
  return <div className="space-y-2"><Error_ text={list.error} />{list.data?.length === 0 && <p>No messages.</p>}{list.data?.map((n) => <div key={n.id} className="card">{n.message}</div>)}</div>;
}
