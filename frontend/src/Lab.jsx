import { useState } from "react";
import { useApi } from "./api";
import { Error_, PatientPicker, useAction } from "./ui";

const STEPS = {
  LAB_TECHNICIAN: { ORDERED: ["collect"], SAMPLE_COLLECTED: ["start"], IN_PROGRESS: ["submit"] },
  PATHOLOGIST: { AWAITING_APPROVAL: ["approve", "reject"] },
  RECEPTIONIST: { ORDERED: ["cancel"] },
  ADMIN: { ORDERED: ["cancel"] },
};

function Order({ o, me, act }) {
  const [text, setText] = useState("");
  const actions = STEPS[me.role]?.[o.status] ?? [];
  const field = actions.includes("submit") ? "result" : actions.includes("reject") ? "reason" : null;
  return (
    <div className="card space-y-2">
      <p><b>{o.code}</b> · {o.test_name} · {o.patient_name} <span className="ml-2 rounded-full bg-slate-100 px-2 py-1 text-xs">{o.status}</span></p>
      {o.result && <p className="whitespace-pre-wrap text-sm">{o.result}</p>}
      {o.review_note && <p className="text-sm text-amber-700">Rejected: {o.review_note}</p>}
      {field && <textarea className="w-full" placeholder={field === "result" ? "Test result" : "Reason (needed to reject)"} value={text} onChange={(e) => setText(e.target.value)} />}
      <div className="row">
        {actions.map((a) => <button key={a} disabled={act.busy} className="capitalize" onClick={() => act.run(`/lab-orders/${o.id}/${a}/`, { version: o.version, ...(field && { [field]: text }) })}>{a}</button>)}
      </div>
    </div>
  );
}

export default function Lab({ me }) {
  const orders = useApi("/lab-orders/", 5000);
  const tests = useApi("/test-types/");
  const branches = useApi("/branches/");
  const [form, setForm] = useState({ patient: "", test_type: "", branch: me.branch?.id ?? "" });
  const act = useAction(orders.reload);
  const select = (key, label, rows) => (
    <select value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })}>
      <option value="">{label}</option>
      {rows?.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
    </select>
  );
  return (
    <div className="space-y-4">
      {["ADMIN", "RECEPTIONIST", "DOCTOR"].includes(me.role) && (
        <div className="card space-y-3">
          <h2 className="font-semibold">New test order</h2>
          <PatientPicker value={form.patient} onChange={(patient) => setForm((f) => ({ ...f, patient }))} />
          <div className="row">
            {select("test_type", "Test", tests.data)}
            {select("branch", "Branch", branches.data)}
            <button disabled={act.busy || !form.patient || !form.test_type || !form.branch} onClick={() => act.run("/lab-orders/", form)}>Create order</button>
          </div>
        </div>
      )}
      <Error_ text={act.error || orders.error} />
      {orders.data?.length === 0 && <p>No lab orders yet.</p>}
      {orders.data?.map((o) => <Order key={o.id} o={o} me={me} act={act} />)}
    </div>
  );
}
