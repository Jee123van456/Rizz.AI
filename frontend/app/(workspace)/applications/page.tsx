"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useAuth } from "@/components/providers";

type Application = { id: string; candidate_id: string; candidate_name: string; vacancy_id: string; vacancy_title: string; status: string; applied_at: string };
type Operations = {
  application_id: string; current_status: string;
  history: { id: string; from_status: string | null; to_status: string; reason: string | null; changed_at: string }[];
  assignments: { id: string; recruiter_id: string; recruiter_name: string; is_active: boolean }[];
  tasks: { id: string; title: string; description: string | null; assigned_to: string; due_at: string | null; status: string }[];
  interviews: { id: string; title: string; scheduled_start: string; scheduled_end: string; mode: string; status: string }[];
  notes: { id: string; note: string; created_at: string }[];
};
const stages = ["applied", "sourcing", "screening", "under_review", "shortlisted", "shared_with_department", "interview", "on_hold", "offered", "hired", "rejected", "withdrawn"];
const nextStatus: Record<string, string[]> = {
  applied: ["sourcing", "screening", "under_review", "withdrawn", "rejected"],
  sourcing: ["screening", "under_review", "shortlisted", "on_hold", "withdrawn", "rejected"],
  screening: ["under_review", "shortlisted", "on_hold", "withdrawn", "rejected"],
  under_review: ["shortlisted", "shared_with_department", "on_hold", "withdrawn", "rejected"],
  shortlisted: ["shared_with_department", "interview", "on_hold", "withdrawn", "rejected"],
  shared_with_department: ["interview", "on_hold", "withdrawn", "rejected"],
  interview: ["offered", "on_hold", "withdrawn", "rejected"],
  on_hold: ["sourcing", "screening", "under_review", "shortlisted", "interview", "withdrawn", "rejected"],
  offered: ["hired", "withdrawn", "rejected"],
  hired: [], rejected: [], withdrawn: [],
};
const stageLabel = (value: string) => value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

export default function ApplicationsPage() {
  const { api, user } = useAuth();
  const [rows, setRows] = useState<Application[]>([]);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [selected, setSelected] = useState("");
  const [operations, setOperations] = useState<Operations | null>(null);
  const [note, setNote] = useState("");
  const [taskTitle, setTaskTitle] = useState("");
  const [taskDue, setTaskDue] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const params = new URLSearchParams({ page: "1", page_size: "100" });
      if (status) params.set("status", status);
      setRows(await api<Application[]>(`/api/applications?${params}`));
    } catch (reason) { setError((reason as Error).message); }
    finally { setLoading(false); }
  }, [api, status]);

  useEffect(() => { void load(); }, [load]);

  async function openOperations(applicationId: string) {
    setSelected(applicationId); setError(""); setNotice("");
    try { setOperations(await api<Operations>(`/api/ats/applications/${applicationId}/operations`)); }
    catch (reason) { setError((reason as Error).message); }
  }

  async function move(row: Application, next: string) {
    const reason = window.prompt("Reason for this stage change (optional)");
    try {
      await api(`/api/applications/${row.id}/status?status=${next}${reason ? `&reason=${encodeURIComponent(reason)}` : ""}`, { method: "PATCH" });
      setNotice(`Candidate moved to ${stageLabel(next)}.`);
      await load();
      if (selected === row.id) await openOperations(row.id);
    } catch (reasonError) { setError((reasonError as Error).message); }
  }

  async function assignToMe(row: Application) {
    if (!user) return;
    try {
      await api(`/api/ats/applications/${row.id}/assignment`, { method: "POST", body: JSON.stringify({ recruiter_id: user.id, is_active: true }) });
      setNotice("Application assigned to you.");
      await openOperations(row.id);
    } catch (reason) { setError((reason as Error).message); }
  }

  async function submitNote(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected || !note.trim()) return;
    setBusy(true); setError("");
    try {
      await api(`/api/ats/applications/${selected}/notes`, { method: "POST", body: JSON.stringify({ note: note.trim() }) });
      setNote(""); setNotice("Candidate note added.");
      await openOperations(selected);
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }

  async function submitTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected || !taskTitle.trim() || !user) return;
    setBusy(true); setError("");
    try {
      await api(`/api/ats/applications/${selected}/tasks`, {
        method: "POST",
        body: JSON.stringify({ title: taskTitle.trim(), assigned_to: user.id, due_at: taskDue ? new Date(taskDue).toISOString() : null }),
      });
      setTaskTitle(""); setTaskDue(""); setNotice("Recruiter task created.");
      await openOperations(selected);
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }

  async function updateTask(taskId: string, nextStatusValue: string) {
    try {
      await api(`/api/ats/tasks/${taskId}`, { method: "PATCH", body: JSON.stringify({ status: nextStatusValue }) });
      setNotice("Task updated.");
      if (selected) await openOperations(selected);
    } catch (reason) { setError((reason as Error).message); }
  }

  async function scheduleInterview() {
    if (!selected) return;
    const title = window.prompt("Interview title", "Recruiter Interview");
    if (!title) return;
    const start = window.prompt("Interview start (ISO date/time)", new Date(Date.now() + 86400000).toISOString());
    if (!start) return;
    const end = new Date(new Date(start).getTime() + 3600000).toISOString();
    setBusy(true); setError("");
    try {
      await api(`/api/ats/applications/${selected}/interviews`, {
        method: "POST",
        body: JSON.stringify({ title, scheduled_start: start, scheduled_end: end, mode: "online", interviewer_ids: user ? [user.id] : [] }),
      });
      setNotice("Interview scheduled.");
      await openOperations(selected);
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }

  return <div>
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div><p className="text-xs font-medium text-accent">Rizz ATS</p><h1 className="mt-2 text-3xl font-semibold tracking-tight">Applications</h1><p className="mt-2 text-sm text-muted">Pipeline stages, assignments, tasks, notes and interviews.</p></div>
      <select aria-label="Filter by stage" value={status} onChange={(event) => setStatus(event.target.value)} className="rounded-lg border border-line bg-white px-3 py-2 text-xs"><option value="">All stages</option>{stages.map((stage) => <option key={stage} value={stage}>{stageLabel(stage)}</option>)}</select>
    </div>
    {error && <p role="alert" className="mt-5 rounded-lg bg-rose-50 p-3 text-xs text-rose-700">{error}</p>}
    {notice && <p role="status" className="mt-5 rounded-lg bg-emerald-50 p-3 text-xs text-emerald-800">{notice}</p>}
    <div className="mt-7 grid gap-5 xl:grid-cols-[minmax(0,1.35fr)_420px]">
      <section className="overflow-hidden rounded-xl border border-line bg-white shadow-card">
        <div className="overflow-x-auto"><table className="w-full min-w-[760px] text-left"><thead><tr className="border-b border-line bg-canvas/60 text-[10px] uppercase tracking-wider text-muted"><th className="px-5 py-3 font-semibold">Candidate</th><th className="px-4 py-3 font-semibold">Vacancy</th><th className="px-4 py-3 font-semibold">Applied</th><th className="px-4 py-3 font-semibold">Stage</th><th className="px-5 py-3 font-semibold">Actions</th></tr></thead><tbody>
          {loading ? <tr><td colSpan={5} className="px-5 py-12 text-center text-sm text-muted">Loading applications…</td></tr> : rows.length === 0 ? <tr><td colSpan={5} className="px-5 py-12 text-center"><p className="text-sm font-medium">No applications found</p></td></tr> : rows.map((row) => <tr key={row.id} className="border-b border-line last:border-0"><td className="px-5 py-4"><button onClick={() => void openOperations(row.id)} className="text-left"><p className="text-xs font-semibold hover:text-accent">{row.candidate_name}</p><p className="mt-1 font-mono text-[10px] text-muted">{row.candidate_id.slice(0, 8)}</p></button></td><td className="px-4 py-4 text-xs text-muted">{row.vacancy_title}</td><td className="px-4 py-4 text-xs text-muted">{new Date(row.applied_at).toLocaleDateString()}</td><td className="px-4 py-4"><span className="rounded-full bg-canvas px-2.5 py-1 text-[10px] font-medium">{stageLabel(row.status)}</span></td><td className="px-5 py-4"><div className="flex gap-2"><select aria-label={`Move ${row.candidate_name}`} value="" onChange={(event) => event.target.value && void move(row, event.target.value)} className="rounded-lg border border-line bg-white px-2.5 py-2 text-[11px]"><option value="">Move…</option>{(nextStatus[row.status] ?? []).map((next) => <option key={next} value={next}>{stageLabel(next)}</option>)}</select><button onClick={() => void assignToMe(row)} className="rounded-lg border border-line px-2.5 py-2 text-[11px]">Assign me</button></div></td></tr>)}
        </tbody></table></div>
      </section>
      <aside className="h-fit rounded-xl border border-line bg-white shadow-card">
        <div className="border-b border-line p-5"><h2 className="text-sm font-semibold">Application operations</h2><p className="mt-1 text-xs text-muted">Select an application to manage its work.</p></div>
        {!operations ? <p className="p-8 text-center text-xs text-muted">No application selected.</p> : <div className="max-h-[680px] overflow-y-auto p-5">
          <div className="flex items-center justify-between"><span className="rounded-full bg-canvas px-2.5 py-1 text-[10px] font-semibold">{stageLabel(operations.current_status)}</span><button disabled={busy} onClick={() => void scheduleInterview()} className="rounded-lg bg-[#17212b] px-3 py-2 text-[11px] font-semibold text-white">Schedule interview</button></div>
          <section className="mt-5"><h3 className="text-xs font-semibold">Recruiter assignments</h3>{operations.assignments.length === 0 ? <p className="mt-2 text-[11px] text-muted">No active recruiter assigned.</p> : <div className="mt-2 flex flex-wrap gap-2">{operations.assignments.map((assignment) => <span key={assignment.id} className="rounded-full border border-line px-2 py-1 text-[10px]">{assignment.recruiter_name}</span>)}</div>}</section>
          <section className="mt-5"><h3 className="text-xs font-semibold">Tasks</h3><form onSubmit={submitTask} className="mt-2 grid grid-cols-[1fr_120px] gap-2"><input required value={taskTitle} onChange={(event) => setTaskTitle(event.target.value)} placeholder="Task title" className="rounded-lg border border-line px-2 py-2 text-[11px]"/><input type="date" value={taskDue} onChange={(event) => setTaskDue(event.target.value)} className="rounded-lg border border-line px-2 py-2 text-[11px]"/><button disabled={busy} className="col-span-2 rounded-lg border border-line py-2 text-[11px] font-medium">Create task</button></form><div className="mt-3 space-y-2">{operations.tasks.map((task) => <div key={task.id} className="rounded-lg bg-canvas p-3"><p className="text-[11px] font-semibold">{task.title}</p><select value={task.status} onChange={(event) => void updateTask(task.id, event.target.value)} className="mt-2 rounded border border-line bg-white px-2 py-1 text-[10px]"><option value="open">Open</option><option value="in_progress">In progress</option><option value="done">Done</option><option value="cancelled">Cancelled</option></select></div>)}</div></section>
          <section className="mt-5"><h3 className="text-xs font-semibold">Candidate notes</h3><form onSubmit={submitNote} className="mt-2"><textarea required rows={3} value={note} onChange={(event) => setNote(event.target.value)} placeholder="Add an internal note…" className="w-full rounded-lg border border-line px-3 py-2 text-[11px]"/><button disabled={busy} className="mt-2 w-full rounded-lg border border-line py-2 text-[11px] font-medium">Add note</button></form><div className="mt-3 space-y-2">{operations.notes.map((item) => <div key={item.id} className="rounded-lg bg-canvas p-3"><p className="text-[11px] leading-5">{item.note}</p><p className="mt-1 text-[9px] text-muted">{new Date(item.created_at).toLocaleString()}</p></div>)}</div></section>
          <section className="mt-5"><h3 className="text-xs font-semibold">Stage history</h3><div className="mt-2 space-y-2">{operations.history.map((item) => <div key={item.id} className="border-l-2 border-accent pl-3"><p className="text-[10px] font-medium">{item.from_status ? `${stageLabel(item.from_status)} → ` : ""}{stageLabel(item.to_status)}</p>{item.reason && <p className="mt-1 text-[10px] text-muted">{item.reason}</p>}<p className="mt-1 text-[9px] text-muted">{new Date(item.changed_at).toLocaleString()}</p></div>)}</div></section>
          {operations.interviews.length > 0 && <section className="mt-5"><h3 className="text-xs font-semibold">Interviews</h3><div className="mt-2 space-y-2">{operations.interviews.map((item) => <div key={item.id} className="rounded-lg bg-canvas p-3"><p className="text-[11px] font-semibold">{item.title}</p><p className="mt-1 text-[10px] text-muted">{new Date(item.scheduled_start).toLocaleString()} · {item.mode}</p></div>)}</div></section>}
        </div>}
      </aside>
    </div>
  </div>;
}
