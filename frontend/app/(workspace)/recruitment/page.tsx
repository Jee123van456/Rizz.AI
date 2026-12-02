"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useAuth } from "@/components/providers";

type Department = { id: string; name: string; code: string };
type Vacancy = { id: string; department_id: string; title: string; description: string | null; experience_min_months: number | null; experience_max_months: number | null; status: string; created_at: string };

export default function RecruitmentPage() {
  const { api } = useAuth();
  const [vacancies, setVacancies] = useState<Vacancy[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [form, setForm] = useState({ department_id: "", title: "", description: "", experience_min_months: "0", experience_max_months: "" });
  const load = useCallback(async () => {
    setLoading(true);
    try { const [jobs, depts] = await Promise.all([api<Vacancy[]>("/api/vacancies"), api<Department[]>("/api/departments")]); setVacancies(jobs); setDepartments(depts); }
    catch (reason) { setError((reason as Error).message); }
    finally { setLoading(false); }
  }, [api]);
  useEffect(() => {
    let active = true;
    void Promise.all([api<Vacancy[]>("/api/vacancies"), api<Department[]>("/api/departments")])
      .then(([jobs, depts]) => { if (active) { setVacancies(jobs); setDepartments(depts); setError(""); } })
      .catch((reason: Error) => { if (active) setError(reason.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [api]);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      await api<Vacancy>("/api/vacancies", { method: "POST", body: JSON.stringify({ ...form, experience_min_months: Number(form.experience_min_months), experience_max_months: form.experience_max_months ? Number(form.experience_max_months) : null, status: "draft" }) });
      setNotice("Vacancy created as a draft."); setForm({ department_id: "", title: "", description: "", experience_min_months: "0", experience_max_months: "" }); await load();
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }
  async function submitForApproval(vacancy: Vacancy) {
    setError("");
    try { await api(`/api/vacancies/${vacancy.id}/status?status=pending_approval`, { method: "PATCH" }); setNotice(`“${vacancy.title}” sent for approval.`); await load(); }
    catch (reason) { setError((reason as Error).message); }
  }
  async function approve(vacancy: Vacancy) {
    setError("");
    try { await api(`/api/vacancies/${vacancy.id}/status?status=open`, { method: "PATCH" }); setNotice(`“${vacancy.title}” is approved and open.`); await load(); }
    catch (reason) { setError((reason as Error).message); }
  }
  const departmentName = (id: string) => departments.find((department) => department.id === id)?.name ?? "Department";
  return <div>
    <div><p className="text-xs font-medium text-accent">Rizz Hire</p><h1 className="mt-2 text-3xl font-semibold tracking-tight">Recruitment</h1><p className="mt-2 text-sm text-muted">Manage openings and move approved roles into your hiring pipeline.</p></div>
    {error && <p role="alert" className="mt-5 rounded-lg bg-rose-50 p-3 text-xs text-rose-700">{error}</p>}{notice && <p role="status" className="mt-5 rounded-lg bg-emerald-50 p-3 text-xs text-emerald-800">{notice}</p>}
    <div className="mt-7 grid gap-5 xl:grid-cols-[minmax(0,1.4fr)_minmax(300px,.6fr)]">
      <section className="rounded-xl border border-line bg-white shadow-card"><div className="border-b border-line p-5"><h2 className="text-sm font-semibold">Vacancy board</h2><p className="mt-1 text-xs text-muted">Drafts need approval before applications can be recorded.</p></div>
        {loading ? <p className="p-10 text-center text-sm text-muted">Loading vacancies…</p> : vacancies.length === 0 ? <div className="p-12 text-center"><p className="text-sm font-medium">No vacancies yet</p><p className="mt-1 text-xs text-muted">Create a draft to start a recruitment workflow.</p></div> : <div className="divide-y divide-line">{vacancies.map((vacancy) => <article key={vacancy.id} className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between"><div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><h3 className="text-sm font-semibold">{vacancy.title}</h3><span className={`rounded-full px-2 py-1 text-[10px] font-medium capitalize ${vacancy.status === "open" ? "bg-emerald-50 text-emerald-800" : vacancy.status === "pending_approval" ? "bg-amber-50 text-amber-800" : "bg-canvas text-muted"}`}>{vacancy.status.replaceAll("_", " ")}</span></div><p className="mt-1 text-xs text-muted">{departmentName(vacancy.department_id)} · {vacancy.experience_min_months ?? 0}+ months experience · Added {new Date(vacancy.created_at).toLocaleDateString()}</p>{vacancy.description && <p className="mt-2 line-clamp-2 text-xs text-muted">{vacancy.description}</p>}</div>{vacancy.status === "draft" && <button onClick={() => void submitForApproval(vacancy)} className="shrink-0 rounded-lg border border-line px-3 py-2 text-xs font-medium hover:bg-canvas">Submit for approval</button>}{vacancy.status === "pending_approval" && <button onClick={() => void approve(vacancy)} className="shrink-0 rounded-lg bg-accent px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-700">Approve opening</button>}</article>)}</div>}
      </section>
      <section className="h-fit rounded-xl border border-line bg-white p-5 shadow-card"><p className="text-[10px] font-semibold uppercase tracking-[.15em] text-accent">Create opening</p><h2 className="mt-1 text-sm font-semibold">New vacancy</h2><form onSubmit={submit} className="mt-5 space-y-3">
        <label className="block"><span className="mb-1.5 block text-[11px] font-medium">Job title *</span><input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
        <label className="block"><span className="mb-1.5 block text-[11px] font-medium">Department *</span><select required value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })} className="w-full rounded-lg border border-line bg-white px-3 py-2.5 text-xs"><option value="">Select department</option>{departments.map((department) => <option key={department.id} value={department.id}>{department.name}</option>)}</select>{departments.length === 0 && !loading && <span className="mt-1 block text-[10px] text-amber-700">No active departments are configured.</span>}</label>
        <div className="grid grid-cols-2 gap-3"><label className="block"><span className="mb-1.5 block text-[11px] font-medium">Minimum months</span><input type="number" min="0" value={form.experience_min_months} onChange={(e) => setForm({ ...form, experience_min_months: e.target.value })} className="w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label><label className="block"><span className="mb-1.5 block text-[11px] font-medium">Maximum months</span><input type="number" min="0" value={form.experience_max_months} onChange={(e) => setForm({ ...form, experience_max_months: e.target.value })} className="w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label></div>
        <label className="block"><span className="mb-1.5 block text-[11px] font-medium">Role description</span><textarea rows={4} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full resize-y rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
        <button disabled={busy || departments.length === 0} className="w-full rounded-lg bg-[#17212b] px-4 py-2.5 text-xs font-semibold text-white disabled:opacity-50">{busy ? "Saving…" : "Create draft"}</button>
      </form></section>
    </div>
  </div>;
}
