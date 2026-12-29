import { useState } from "react";
import { useApi } from "./api";
import { Error_, PatientPicker, useAction } from "./ui";

const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Dhaka" });

function NewSession({ date, reload }) {
  const doctors = useApi("/doctors/");
  const branches = useApi("/branches/");
  const [form, setForm] = useState({ doctor: "", branch: "", start_time: "10:00", end_time: "20:00" });
  const act = useAction(reload);
  const field = (key) => ({ value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }) });
  const select = (key, rows) => (
    <select aria-label={key} {...field(key)}>
      <option value="">Select {key}</option>
      {rows?.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
    </select>
  );
  return (
    <details className="card">
      <summary className="cursor-pointer font-semibold">New doctor session on {date}</summary>
      <div className="row mt-3">
        {select("doctor", doctors.data)}
        {select("branch", branches.data)}
        <input type="time" aria-label="Start time" {...field("start_time")} />
        <input type="time" aria-label="End time" {...field("end_time")} />
        <button disabled={act.busy || !form.doctor || !form.branch} onClick={() => act.run("/sessions/", { ...form, date })}>Create</button>
      </div>
      <Error_ text={act.error} />
    </details>
  );
}

export default function Queue({ me }) {
  const [date, setDate] = useState(today);
  const [id, setId] = useState("");
  const [patient, setPatient] = useState("");
  const sessions = useApi(`/sessions/?date=${date}`);
  const queue = useApi(id && `/sessions/${id}/queue/`, 5000);
  const slots = useApi(id && `/sessions/${id}/slots/`, 10000);
  const desk = ["ADMIN", "RECEPTIONIST"].includes(me.role);
  const manager = desk || me.role === "DOCTOR";
  const canList = manager || me.role === "PATIENT";
  const list = useApi(id && canList ? `/appointments/?session=${id}` : "", 5000);
  const act = useAction(() => Promise.all([queue.reload(), slots.reload(), list.reload()]));
  const q = queue.data;
  const open = q && q.status !== "CANCELLED";
  const now = new Date().toLocaleTimeString("en-GB", { timeZone: "Asia/Dhaka", hour: "2-digit", minute: "2-digit" });
  const passed = (time) => date < today() || (date === today() && time <= now);

  return (
    <div className="space-y-4">
      <div className="row">
        <input type="date" value={date} onChange={(e) => { setDate(e.target.value); setId(""); }} />
        <select value={id} onChange={(e) => setId(e.target.value)}>
          <option value="">Choose a doctor session</option>
          {sessions.data?.map((s) => <option key={s.id} value={s.id}>{s.doctor_name}, {s.branch_name}, {s.start_time.slice(0, 5)}{s.status === "CANCELLED" ? " (cancelled)" : ""}</option>)}
        </select>
      </div>
      {desk && <NewSession date={date} reload={sessions.reload} />}
      <Error_ text={act.error || sessions.error || queue.error} />
      {q && (
        <div className="card space-y-2" aria-live="polite">
          <p className="text-sm text-slate-500">Now serving{q.status === "CANCELLED" && " (session cancelled)"}</p>
          <p className="text-5xl font-bold text-teal-700">{q.now_serving ?? "–"}</p>
          <p className="text-sm">Waiting: {q.waiting_serials.join(", ") || "nobody"}{q.delay_minutes > 0 && ` · Doctor is ${q.delay_minutes} min late`}</p>
          {q.mine && <p className="rounded-lg bg-teal-50 p-3">Your serial is <b>{q.mine.serial}</b> ({q.mine.status}). {q.mine.patients_ahead} ahead, expected around {new Date(q.mine.expected_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}.</p>}
          {manager && open && (
            <div className="row">
              <button disabled={act.busy} onClick={() => act.run(`/sessions/${id}/call-next/`, { current_appointment_id: q.current_appointment_id })}>Call next</button>
              <button disabled={act.busy} onClick={() => act.run(`/sessions/${id}/delay/`, { minutes: q.delay_minutes + 15 })}>Delay +15 min</button>
              <button disabled={act.busy} onClick={() => confirm("Cancel this session and notify patients?") && act.run(`/sessions/${id}/cancel/`)}>Cancel session</button>
            </div>
          )}
        </div>
      )}
      {(desk || me.role === "PATIENT") && open && slots.data && (
        <div className="card space-y-3">
          <h2 className="font-semibold">Book a slot</h2>
          <PatientPicker value={patient} onChange={setPatient} />
          <div className="row">
            {slots.data.map((s) => (
              <button key={s.time} disabled={!s.available || passed(s.time) || !patient || act.busy}
                onClick={() => act.run("/appointments/", { session: id, patient, slot_time: s.time })}>{s.time}</button>
            ))}
          </div>
        </div>
      )}
      {list.data?.map((a) => (
        <div key={a.id} className="card row justify-between">
          <span><b>#{a.serial}</b> {a.patient_name} · {a.slot_time.slice(0, 5)} · {a.status}</span>
          <span className="row">
            {desk && ["BOOKED", "NO_SHOW"].includes(a.status) && <button onClick={() => act.run(`/appointments/${a.id}/check-in/`)}>Check in</button>}
            {desk && ["BOOKED", "CHECKED_IN"].includes(a.status) && <button onClick={() => act.run(`/appointments/${a.id}/no-show/`)}>No show</button>}
            {(desk ? ["BOOKED", "CHECKED_IN"] : me.role === "PATIENT" ? ["BOOKED"] : []).includes(a.status) && <button onClick={() => act.run(`/appointments/${a.id}/cancel/`)}>Cancel</button>}
          </span>
        </div>
      ))}
    </div>
  );
}
