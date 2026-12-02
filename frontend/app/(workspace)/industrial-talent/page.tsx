"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useAuth } from "@/components/providers";

type Department = { id: string; name: string; code: string; active_requirements: number; shortlisted: number };
type Overview = { total_resumes: number; total_candidates: number; active_requirements: number; shortlisted_candidates: number; departments: Department[] };
type Requirement = { id: string; department_id: string; title: string; job_role: string | null; number_of_positions: number; experience_min_months: number; experience_max_months: number | null; status: string; definition: Record<string, unknown>; version: number };
type Candidate = { id: string; full_name: string; email: string | null; current_company: string | null; total_experience_months: number | null; highest_qualification: string | null };
type Discovery = { candidate: Candidate; evaluation_id: string; match_score: number; match_category: string; matched_skills: string[]; missing_skills: string[]; evidence: { resume_id: string; filename: string; version: number; processing_status: string }[] };
type Shortlist = { id: string; candidate_id: string; candidate_name: string; stage: string };

const STAGES = ["Discovered", "Under Review", "Shortlisted", "Shared with Department", "Interview", "On Hold", "Rejected", "Selected"];

export default function IndustrialTalentPage() {
  const { api } = useAuth();
  const [overview, setOverview] = useState<Overview | null>(null);
  const [requirements, setRequirements] = useState<Requirement[]>([]);
  const [departmentId, setDepartmentId] = useState("");
  const [selectedRequirement, setSelectedRequirement] = useState("");
  const [results, setResults] = useState<Discovery[]>([]);
  const [shortlist, setShortlist] = useState<Shortlist[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [form, setForm] = useState({
    title: "", job_role: "", number_of_positions: "1", experience_min_months: "60",
    required_qualification: "", required_skills: "", preferred_skills: "", equipment_exposure: "",
    process_knowledge: "", certifications: "", responsibilities: "", mandatory_requirements: "", additional_notes: "",
  });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [data, rows] = await Promise.all([
        api<Overview>("/api/industrial/overview"),
        api<Requirement[]>(`/api/industrial/requirements${departmentId ? `?department_id=${departmentId}` : ""}`),
      ]);
      setOverview(data);
      setRequirements(rows);
      if (!departmentId && data.departments.length) setDepartmentId(data.departments[0].id);
      if (!selectedRequirement && rows.length) setSelectedRequirement(rows[0].id);
      setError("");
    } catch (reason) { setError((reason as Error).message); }
    finally { setLoading(false); }
  }, [api, departmentId, selectedRequirement]);

  useEffect(() => { void load(); }, [load]);

  useEffect(() => {
    if (!selectedRequirement) { setResults([]); setShortlist([]); return; }
    void api<{ results: Discovery[] }>(`/api/industrial/requirements/${selectedRequirement}/discover?page_size=25`, { method: "POST" }).then((data) => setResults(data.results)).catch(() => setResults([]));
  }, [api, selectedRequirement]);

  async function createRequirement(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!departmentId) { setError("Select a department."); return; }
    setBusy(true); setError(""); setNotice("");
    const csv = (value: string) => value.split(",").map((item) => item.trim()).filter(Boolean);
    try {
      const created = await api<Requirement>("/api/industrial/requirements", {
        method: "POST",
        body: JSON.stringify({
          department_id: departmentId, title: form.title, job_role: form.job_role || null,
          number_of_positions: Number(form.number_of_positions), experience_min_months: Number(form.experience_min_months),
          status: "active", required_qualification: form.required_qualification || null,
          preferred_qualification: null, required_skills: csv(form.required_skills), preferred_skills: csv(form.preferred_skills),
          industrial_experience: [], manufacturing_experience: [], equipment_exposure: csv(form.equipment_exposure),
          process_knowledge: csv(form.process_knowledge), certifications: csv(form.certifications),
          responsibilities: form.responsibilities || null, mandatory_requirements: csv(form.mandatory_requirements),
          preferred_requirements: [], additional_notes: form.additional_notes || null,
        }),
      });
      setSelectedRequirement(created.id);
      setNotice("Recruitment requirement created and active.");
      setForm({ title: "", job_role: "", number_of_positions: "1", experience_min_months: "60", required_qualification: "", required_skills: "", preferred_skills: "", equipment_exposure: "", process_knowledge: "", certifications: "", responsibilities: "", mandatory_requirements: "", additional_notes: "" });
      await load();
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }

  async function discover() {
    if (!selectedRequirement) return;
    setBusy(true); setError("");
    try {
      const response = await api<{ results: Discovery[] }>(`/api/industrial/requirements/${selectedRequirement}/discover?page_size=100${query ? `&q=${encodeURIComponent(query)}` : ""}`, { method: "POST" });
      setResults(response.results);
      setNotice(`${response.results.length} authorized candidate records evaluated.`);
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }

  async function loadShortlist() {
    if (!selectedRequirement) return;
    try { setShortlist(await api<Shortlist[]>(`/api/industrial/requirements/${selectedRequirement}/shortlist`)); }
    catch (reason) { setError((reason as Error).message); }
  }

  useEffect(() => { void loadShortlist(); }, [selectedRequirement]);

  async function addToShortlist(candidateId: string) {
    if (!selectedRequirement) return;
    setError(""); setNotice("");
    try {
      await api(`/api/industrial/requirements/${selectedRequirement}/shortlist`, { method: "POST", body: JSON.stringify({ candidate_id: candidateId }) });
      setNotice("Candidate added to the persistent department shortlist.");
      await loadShortlist();
    } catch (reason) { setError((reason as Error).message); }
  }

  async function changeStage(shortlistId: string, stage: string) {
    setError("");
    try {
      await api(`/api/industrial/shortlist/${shortlistId}/stage`, { method: "PATCH", body: JSON.stringify({ stage }) });
      setNotice(`Candidate moved to ${stage}.`);
      await loadShortlist();
    } catch (reason) { setError((reason as Error).message); }
  }

  const department = overview?.departments.find((item) => item.id === departmentId);
  return <div>
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div><p className="text-xs font-medium text-accent">Industrial Talent Intelligence</p><h1 className="mt-2 text-3xl font-semibold tracking-tight">Industrial Talent Portal</h1><p className="mt-2 text-sm text-muted">Evidence-led discovery and department shortlisting.</p></div>
      <label className="text-xs font-medium">Department<select value={departmentId} onChange={(event) => { setDepartmentId(event.target.value); setSelectedRequirement(""); }} className="ml-2 rounded-lg border border-line bg-white px-3 py-2"><option value="">Select department</option>{overview?.departments.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
    </div>
    {error && <p role="alert" className="mt-5 rounded-lg bg-rose-50 p-3 text-xs text-rose-700">{error}</p>}
    {notice && <p role="status" className="mt-5 rounded-lg bg-emerald-50 p-3 text-xs text-emerald-800">{notice}</p>}
    <div className="mt-7 grid grid-cols-2 gap-3 lg:grid-cols-4">
      {[["Candidates", overview?.total_candidates ?? 0], ["Resumes", overview?.total_resumes ?? 0], ["Active requirements", overview?.active_requirements ?? 0], ["Shortlisted", overview?.shortlisted_candidates ?? 0]].map(([label, value]) => <div key={String(label)} className="rounded-xl border border-line bg-white p-5 shadow-card"><p className="text-[10px] font-semibold uppercase tracking-wider text-muted">{label}</p><p className="mt-2 text-2xl font-semibold">{value}</p></div>)}
    </div>
    <div className="mt-5 grid gap-5 xl:grid-cols-[280px_minmax(0,1fr)]">
      <aside className="space-y-5">
        <section className="rounded-xl border border-line bg-white p-4 shadow-card"><p className="text-[10px] font-semibold uppercase tracking-wider text-accent">Department directory</p><div className="mt-3 space-y-1">{overview?.departments.map((item) => <button key={item.id} onClick={() => { setDepartmentId(item.id); setSelectedRequirement(""); }} className={`w-full rounded-lg px-3 py-2.5 text-left text-xs ${departmentId === item.id ? "bg-[#17212b] text-white" : "hover:bg-canvas"}`}><span className="block font-semibold">{item.name}</span><span className={`mt-1 block text-[10px] ${departmentId === item.id ? "text-slate-300" : "text-muted"}`}>{item.active_requirements} active · {item.shortlisted} shortlisted</span></button>)}</div></section>
        <section className="rounded-xl border border-line bg-white p-4 shadow-card"><p className="text-[10px] font-semibold uppercase tracking-wider text-accent">Active requirements</p>{requirements.length === 0 ? <p className="mt-3 text-xs text-muted">No requirements for this department.</p> : <div className="mt-3 space-y-2">{requirements.map((row) => <button key={row.id} onClick={() => setSelectedRequirement(row.id)} className={`w-full rounded-lg border p-3 text-left ${selectedRequirement === row.id ? "border-accent bg-emerald-50/50" : "border-line"}`}><span className="block text-xs font-semibold">{row.title}</span><span className="mt-1 block text-[10px] capitalize text-muted">{row.status} · v{row.version} · {row.number_of_positions} position(s)</span></button>)}</div>}</section>
      </aside>
      <div className="space-y-5">
        <section className="rounded-xl border border-line bg-white p-5 shadow-card">
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center"><div><p className="text-[10px] font-semibold uppercase tracking-wider text-accent">{department?.name ?? "Department"}</p><h2 className="mt-1 text-sm font-semibold">Create manpower requirement</h2></div></div>
          <form onSubmit={createRequirement} className="mt-4 grid gap-3 md:grid-cols-2">
            <label className="text-[11px] font-medium">Requirement title *<input required value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="text-[11px] font-medium">Job role<input value={form.job_role} onChange={(event) => setForm({ ...form, job_role: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="text-[11px] font-medium">Positions<input type="number" min="1" value={form.number_of_positions} onChange={(event) => setForm({ ...form, number_of_positions: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="text-[11px] font-medium">Minimum experience (months)<input type="number" min="0" value={form.experience_min_months} onChange={(event) => setForm({ ...form, experience_min_months: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="text-[11px] font-medium">Required qualification<input value={form.required_qualification} onChange={(event) => setForm({ ...form, required_qualification: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="text-[11px] font-medium">Required skills (comma separated)<input value={form.required_skills} onChange={(event) => setForm({ ...form, required_skills: event.target.value })} placeholder="PLC, hydraulic, preventive maintenance" className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="text-[11px] font-medium">Preferred skills (comma separated)<input value={form.preferred_skills} onChange={(event) => setForm({ ...form, preferred_skills: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="text-[11px] font-medium">Equipment exposure<input value={form.equipment_exposure} onChange={(event) => setForm({ ...form, equipment_exposure: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="text-[11px] font-medium">Process knowledge<input value={form.process_knowledge} onChange={(event) => setForm({ ...form, process_knowledge: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="text-[11px] font-medium">Certifications<input value={form.certifications} onChange={(event) => setForm({ ...form, certifications: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="md:col-span-2 text-[11px] font-medium">Mandatory requirements<input value={form.mandatory_requirements} onChange={(event) => setForm({ ...form, mandatory_requirements: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="md:col-span-2 text-[11px] font-medium">Responsibilities<textarea rows={3} value={form.responsibilities} onChange={(event) => setForm({ ...form, responsibilities: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <label className="md:col-span-2 text-[11px] font-medium">Recruiter notes<textarea rows={2} value={form.additional_notes} onChange={(event) => setForm({ ...form, additional_notes: event.target.value })} className="mt-1.5 w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>
            <button disabled={busy || !departmentId} className="md:col-span-2 rounded-lg bg-[#17212b] px-4 py-2.5 text-xs font-semibold text-white disabled:opacity-50">{busy ? "Saving…" : "Create active requirement"}</button>
          </form>
        </section>
        <section className="rounded-xl border border-line bg-white shadow-card">
          <div className="flex flex-col gap-3 border-b border-line p-5 sm:flex-row sm:items-center sm:justify-between"><div><h2 className="text-sm font-semibold">Candidate discovery and evidence</h2><p className="mt-1 text-xs text-muted">Real organization records evaluated against the selected requirement.</p></div><div className="flex gap-2"><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Name, company, qualification…" className="w-52 rounded-lg border border-line px-3 py-2 text-xs"/><button disabled={!selectedRequirement || busy} onClick={() => void discover()} className="rounded-lg bg-accent px-3 py-2 text-xs font-semibold text-white disabled:opacity-50">Search</button></div></div>
          {loading ? <p className="p-10 text-center text-sm text-muted">Loading portal…</p> : results.length === 0 ? <div className="p-12 text-center"><p className="text-sm font-medium">No evaluated candidates yet</p><p className="mt-1 text-xs text-muted">Create or select a requirement, then search the resume repository.</p></div> : <div className="divide-y divide-line">{results.map((row) => <article key={row.candidate.id} className="p-5"><div className="flex flex-col justify-between gap-3 sm:flex-row"><div><p className="text-sm font-semibold">{row.candidate.full_name}</p><p className="mt-1 text-xs text-muted">{row.candidate.current_company ?? "Current company unverified"} · {row.candidate.highest_qualification ?? "Qualification unverified"}</p></div><div className="flex items-center gap-2"><span className="rounded-full bg-canvas px-2.5 py-1 text-[10px] font-semibold">{row.match_score}%</span><button onClick={() => void addToShortlist(row.candidate.id)} className="rounded-lg border border-line px-3 py-1.5 text-[11px] font-medium hover:bg-canvas">Add to shortlist</button></div></div><p className="mt-3 text-xs font-medium">{row.match_category}</p><div className="mt-2 flex flex-wrap gap-1">{row.matched_skills.map((skill) => <span key={skill} className="rounded bg-emerald-50 px-2 py-1 text-[10px] text-emerald-800">{skill}</span>)}{row.missing_skills.map((skill) => <span key={skill} className="rounded bg-rose-50 px-2 py-1 text-[10px] text-rose-700">Missing: {skill}</span>)}</div>{row.evidence.map((evidence) => <p key={evidence.resume_id} className="mt-2 text-[10px] text-muted">Resume v{evidence.version}: {evidence.filename} · {evidence.processing_status}</p>)}</article>)}</div>}
        </section>
        {selectedRequirement && <section className="rounded-xl border border-line bg-white shadow-card"><div className="border-b border-line p-5"><h2 className="text-sm font-semibold">Department shortlisting board</h2><p className="mt-1 text-xs text-muted">Every stage change is recorded for audit.</p></div>{shortlist.length === 0 ? <p className="p-8 text-center text-xs text-muted">No shortlisted candidates for this requirement.</p> : <div className="divide-y divide-line">{shortlist.map((row) => <div key={row.id} className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"><div><p className="text-xs font-semibold">{row.candidate_name}</p><p className="mt-1 text-[10px] text-muted">Current stage: {row.stage}</p></div><select value={row.stage} onChange={(event) => void changeStage(row.id, event.target.value)} className="rounded-lg border border-line bg-white px-3 py-2 text-xs">{STAGES.map((stage) => <option key={stage}>{stage}</option>)}</select></div>)}</div>}</section>}
      </div>
    </div>
  </div>;
}
