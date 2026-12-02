"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/providers";

type Dashboard = { total_candidates: number; active_vacancies: number; total_applications: number; shortlisted: number; hired: number; pipeline: Record<string, number> };
type Department = { id: string; name: string; code: string };
type DashboardView = { id: string; name: string; widgets: string[]; filters: Record<string, string>; is_shared: boolean };
type Intelligence = { department_hiring: { department_id: string; department: string; open_vacancies: number }[]; vacancy_ageing: { vacancy_id: string; title: string; department: string; age_days: number; application_count: number }[]; recent_activity: { id: string; action: string; entity_type: string; created_at: string }[] };
type CrudEntity = { name: string; can_create: boolean; can_update: boolean; can_delete: boolean };
type AgentResponse = { conversation_id: string; agent: string; intent: string; summary: string; candidates?: { id: string; full_name: string; current_company: string | null; total_experience_months: number | null }[]; requirements?: { id: string; title: string; minimum_experience_months: number }[]; confirmation_required: boolean; follow_up: string[] };
const widgetOptions = [{ id: "kpis", label: "Executive KPIs" }, { id: "pipeline", label: "Application pipeline" }, { id: "outcomes", label: "Hiring outcomes" }, { id: "department_hiring", label: "Department hiring" }, { id: "vacancy_ageing", label: "Vacancy ageing" }, { id: "activity", label: "Recent activity" }];
const empty: Dashboard = { total_candidates: 0, active_vacancies: 0, total_applications: 0, shortlisted: 0, hired: 0, pipeline: {} };
const metrics = [
  { key: "total_candidates", label: "Total candidates", accent: "bg-emerald-500" },
  { key: "active_vacancies", label: "Active vacancies", accent: "bg-blue-500" },
  { key: "total_applications", label: "Applications", accent: "bg-violet-500" },
  { key: "shortlisted", label: "Shortlisted", accent: "bg-amber-500" },
] as const;

export default function OverviewPage() {
  const { api, user } = useAuth();
  const [data, setData] = useState<Dashboard | null>(null);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [department, setDepartment] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [error, setError] = useState("");
  const [widgets, setWidgets] = useState<string[]>(widgetOptions.map((widget) => widget.id));
  const [views, setViews] = useState<DashboardView[]>([]);
  const [viewId, setViewId] = useState("");
  const [layoutName, setLayoutName] = useState("My Command Center");
  const [shared, setShared] = useState(false);
  const [layoutNotice, setLayoutNotice] = useState("");
  const [layoutError, setLayoutError] = useState("");
  const [manageOpen, setManageOpen] = useState(false);
  const [intelligence, setIntelligence] = useState<Intelligence | null>(null);
  const [intelligenceError, setIntelligenceError] = useState("");
  const [crudEntities, setCrudEntities] = useState<CrudEntity[]>([]);
  const [crudEntity, setCrudEntity] = useState("");
  const [crudRows, setCrudRows] = useState<Record<string, unknown>[]>([]);
  const [crudJson, setCrudJson] = useState("{}");
  const [crudEditId, setCrudEditId] = useState("");
  const [crudError, setCrudError] = useState("");
  const [agentOpen, setAgentOpen] = useState(false);
  const [agentMessage, setAgentMessage] = useState("");
  const [agentBusy, setAgentBusy] = useState(false);
  const [agentConversation, setAgentConversation] = useState("");
  const [agentResponses, setAgentResponses] = useState<AgentResponse[]>([]);
  useEffect(() => { void api<DashboardView[]>("/api/dashboard/views").then(setViews).catch(() => setViews([])); }, [api]);
  useEffect(() => { let active = true; const params = new URLSearchParams(); if (department) params.set("department_id", department); if (dateFrom) params.set("date_from", dateFrom); if (dateTo) params.set("date_to", dateTo); void api<Intelligence>(`/api/dashboard/intelligence?${params}`).then((value) => { if (active) { setIntelligence(value); setIntelligenceError(""); } }).catch((reason: Error) => { if (active) setIntelligenceError(reason.message); }); return () => { active = false; }; }, [api, department, dateFrom, dateTo]);
  useEffect(() => { void api<Department[]>("/api/departments").then(setDepartments).catch(() => setDepartments([])); }, [api]);
  useEffect(() => {
    let active = true;
    const params = new URLSearchParams();
    if (department) params.set("department_id", department);
    if (dateFrom) params.set("date_from", dateFrom);
    if (dateTo) params.set("date_to", dateTo);
    void api<Dashboard>(`/api/dashboard?${params}`).then((result) => { if (active) { setData(result); setError(""); } }).catch((reason: Error) => { if (active) setError(reason.message); });
    return () => { active = false; };
  }, [api, department, dateFrom, dateTo]);
  const dashboard = data ?? empty;
  const pipeline = Object.entries(dashboard.pipeline).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...pipeline.map(([, count]) => count));
  async function saveLayout() {
    setLayoutError(""); setLayoutNotice("");
    try {
      const payload = { name: layoutName, widgets, filters: { department_id: department, date_from: dateFrom, date_to: dateTo }, is_shared: shared };
      const saved = await api<DashboardView>(viewId ? `/api/dashboard/views/${viewId}` : "/api/dashboard/views", { method: viewId ? "PUT" : "POST", body: JSON.stringify(payload) });
      setViewId(saved.id); setViews((current) => [saved, ...current.filter((view) => view.id !== saved.id)]); setLayoutNotice("Dashboard layout saved.");
    } catch (reason) { setLayoutError(reason instanceof Error ? reason.message : "Could not save dashboard layout."); }
  }
  function loadLayout(id: string) {
    setViewId(id); const view = views.find((item) => item.id === id);
    if (!view) return;
    setWidgets(view.widgets); setLayoutName(view.name); setShared(view.is_shared);
    setDepartment(view.filters.department_id ?? ""); setDateFrom(view.filters.date_from ?? ""); setDateTo(view.filters.date_to ?? "");
  }
  function moveWidget(widget: string, direction: -1 | 1) {
    setWidgets((current) => { const index = current.indexOf(widget); const next = index + direction; if (index < 0 || next < 0 || next >= current.length) return current; const result = [...current]; [result[index], result[next]] = [result[next], result[index]]; return result; });
  }
  async function loadCrudEntities() {
    try {
      const entities = await api<CrudEntity[]>("/api/dashboard/admin/entities");
      setCrudEntities(entities);
      if (!crudEntity && entities.length) setCrudEntity(entities[0].name);
    } catch (reason) { setCrudError((reason as Error).message); }
  }
  async function loadCrudRows(entity: string) {
    if (!entity) return;
    setCrudError("");
    try { setCrudRows(await api<Record<string, unknown>[]>(`/api/dashboard/admin/entities/${entity}?page_size=50`)); }
    catch (reason) { setCrudError((reason as Error).message); }
  }
  useEffect(() => { void loadCrudEntities(); }, [api]);
  useEffect(() => { void loadCrudRows(crudEntity); setCrudEditId(""); setCrudJson("{}"); }, [crudEntity]);
  async function saveCrudRecord() {
    if (!crudEntity) return;
    let values: Record<string, unknown>;
    try { values = JSON.parse(crudJson) as Record<string, unknown>; }
    catch { setCrudError("JSON fields are invalid."); return; }
    setCrudError("");
    try {
      if (crudEditId) await api(`/api/dashboard/admin/entities/${crudEntity}/${crudEditId}`, { method: "PATCH", body: JSON.stringify({ values }) });
      else await api(`/api/dashboard/admin/entities/${crudEntity}`, { method: "POST", body: JSON.stringify({ values }) });
      setCrudJson("{}"); setCrudEditId(""); await loadCrudRows(crudEntity);
    } catch (reason) { setCrudError((reason as Error).message); }
  }
  async function deleteCrudRecord(rowId: string) {
    if (!window.confirm("Delete this dashboard record? This action is audited.")) return;
    try {
      await api(`/api/dashboard/admin/entities/${crudEntity}/${rowId}`, { method: "DELETE" });
      await loadCrudRows(crudEntity);
    } catch (reason) { setCrudError((reason as Error).message); }
  }
  async function runAgent() {
    const message = agentMessage.trim();
    if (!message) return;
    setAgentBusy(true);
    try {
      const result = await api<AgentResponse>("/api/dashboard/agents/run", {
        method: "POST",
        body: JSON.stringify({ message, conversation_id: agentConversation || null, confirmed_write: false }),
      });
      setAgentConversation(result.conversation_id);
      setAgentResponses((current) => [...current, result]);
      setAgentMessage("");
    } catch (reason) { setCrudError((reason as Error).message); }
    finally { setAgentBusy(false); }
  }
  return <div>
    <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end"><div><p className="text-xs font-medium text-accent">Good to have you back</p><h1 className="mt-2 text-3xl font-semibold tracking-tight">Overview</h1><p className="mt-2 text-sm text-muted">A clear view of your talent pipeline, {user?.full_name.split(" ")[0]}.</p></div>
      <div className="flex flex-wrap gap-2"><select aria-label="Saved dashboard" value={viewId} onChange={(e) => loadLayout(e.target.value)} className="rounded-lg border border-line bg-white px-3 py-2 text-xs"><option value="">Current view</option>{views.map((view) => <option key={view.id} value={view.id}>{view.name}{view.is_shared ? " · Shared" : ""}</option>)}</select><button onClick={() => setManageOpen((open) => !open)} className="rounded-lg border border-line bg-white px-3 py-2 text-xs">Customize</button><input aria-label="From date" type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} className="rounded-lg border border-line bg-white px-3 py-2 text-xs"/><input aria-label="To date" type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} className="rounded-lg border border-line bg-white px-3 py-2 text-xs"/><select aria-label="Department" value={department} onChange={(e) => setDepartment(e.target.value)} className="rounded-lg border border-line bg-white px-3 py-2 text-xs"><option value="">All departments</option>{departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select></div>
    </div>
    {manageOpen && <section aria-label="Customize dashboard" className="mt-5 rounded-xl border border-line bg-white p-5 shadow-card"><div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="text-sm font-semibold">Customize your dashboard</h2><p className="mt-1 text-xs text-muted">Choose widgets and their order, then save this view.</p></div><button onClick={() => { setWidgets(widgetOptions.map((widget) => widget.id)); setViewId(""); setLayoutName("My Command Center"); setShared(false); }} className="text-xs text-muted underline">Reset</button></div><div className="mt-4 grid gap-2 sm:grid-cols-3">{widgetOptions.map((widget) => <label key={widget.id} className="flex items-center gap-2 rounded-lg border border-line p-3 text-xs"><input type="checkbox" checked={widgets.includes(widget.id)} onChange={(event) => setWidgets((current) => event.target.checked ? [...current, widget.id] : current.filter((item) => item !== widget.id))}/>{widget.label}<span className="ml-auto flex gap-1"><button aria-label={`Move ${widget.label} up`} onClick={(event) => { event.preventDefault(); moveWidget(widget.id, -1); }} className="rounded border px-1">↑</button><button aria-label={`Move ${widget.label} down`} onClick={(event) => { event.preventDefault(); moveWidget(widget.id, 1); }} className="rounded border px-1">↓</button></span></label>)}</div><div className="mt-4 flex flex-wrap items-center gap-2"><input aria-label="Dashboard view name" value={layoutName} onChange={(event) => setLayoutName(event.target.value)} maxLength={100} className="rounded-lg border border-line px-3 py-2 text-xs"/><label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={shared} onChange={(event) => setShared(event.target.checked)}/>Share with management</label><button onClick={() => void saveLayout()} className="rounded-lg bg-accent px-3 py-2 text-xs font-semibold text-white">Save view</button></div>{layoutNotice && <p role="status" className="mt-3 text-xs text-emerald-700">{layoutNotice}</p>}{layoutError && <p role="alert" className="mt-3 text-xs text-rose-700">{layoutError}</p>}</section>}
    {error && <div role="alert" className="mt-6 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>}
    <div className="mt-8 flex flex-col gap-5">
    {widgets.includes("kpis") && <section style={{ order: widgets.indexOf("kpis") }} className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{metrics.map((metric) => <article key={metric.key} className="rounded-xl border border-line bg-white p-5 shadow-card"><div className="flex items-center justify-between"><span className="text-xs font-medium text-muted">{metric.label}</span><span className={`h-2 w-2 rounded-full ${metric.accent}`}/></div><p className="mt-5 text-3xl font-semibold tracking-tight">{data ? dashboard[metric.key] : "—"}</p><p className="mt-2 text-[11px] text-muted">From records in your organization</p></article>)}</section>}
    <section style={{ order: Math.min(...["pipeline", "outcomes"].filter((id) => widgets.includes(id)).map((id) => widgets.indexOf(id)), 100) }} className="grid gap-5 xl:grid-cols-[1.35fr_.65fr]">
      {widgets.includes("pipeline") &&
      <article style={{ order: widgets.indexOf("pipeline") }} className="rounded-xl border border-line bg-white p-6 shadow-card"><div className="flex items-start justify-between"><div><h2 className="text-sm font-semibold">Application pipeline</h2><p className="mt-1 text-xs text-muted">Current application stages for the selected period</p></div><span className="rounded-full bg-canvas px-2.5 py-1 text-[10px] font-medium text-muted">LIVE DATA</span></div>
        {error ? <p className="mt-8 text-sm text-muted">Pipeline data is unavailable.</p> : !data ? <p className="mt-8 text-sm text-muted">Loading application data…</p> : pipeline.length === 0 ? <div className="mt-8 rounded-lg border border-dashed border-line p-8 text-center"><p className="text-sm font-medium">No applications yet</p><p className="mt-1 text-xs text-muted">Applications will appear here as candidates enter your pipeline.</p></div> : <div className="mt-7 space-y-5">{pipeline.map(([stage, count]) => <div key={stage} className="grid grid-cols-[105px_1fr_35px] items-center gap-3"><span className="truncate text-xs capitalize text-muted">{stage.replaceAll("_", " ")}</span><div className="h-2 overflow-hidden rounded-full bg-canvas"><div className="h-full rounded-full bg-accent transition-all" style={{ width: `${Math.max(3, count / max * 100)}%` }}/></div><span className="text-right text-xs font-semibold">{count}</span></div>)}</div>}
      </article>}
      {widgets.includes("outcomes") &&
      <article style={{ order: widgets.indexOf("outcomes") }} className="rounded-xl border border-line bg-white p-6 shadow-card"><h2 className="text-sm font-semibold">Hiring outcomes</h2><p className="mt-1 text-xs text-muted">Recorded decisions in the application data</p><div className="mt-7 grid grid-cols-2 gap-3"><div className="rounded-lg bg-emerald-50 p-4"><p className="text-[11px] text-emerald-800">Hired</p><p className="mt-2 text-2xl font-semibold text-emerald-900">{data ? dashboard.hired : "—"}</p></div><div className="rounded-lg bg-amber-50 p-4"><p className="text-[11px] text-amber-800">Shortlisted</p><p className="mt-2 text-2xl font-semibold text-amber-900">{data ? dashboard.shortlisted : "—"}</p></div></div><p className="mt-5 text-[11px] leading-5 text-muted">Counts reflect statuses that recruiters have recorded. The current dataset does not yet include interview or offer timing.</p></article>
      }</section>
    {widgets.includes("department_hiring") && <section style={{ order: widgets.indexOf("department_hiring") }} className="rounded-xl border border-line bg-white p-6 shadow-card"><div className="flex items-start justify-between"><div><h2 className="text-sm font-semibold">Department hiring</h2><p className="mt-1 text-xs text-muted">Current open vacancies by department</p></div><span className="rounded-full bg-canvas px-2.5 py-1 text-[10px] font-medium text-muted">LIVE DATA</span></div>{intelligenceError ? <p role="alert" className="mt-5 text-sm text-rose-700">Department hiring data is unavailable.</p> : !intelligence ? <p className="mt-5 text-sm text-muted">Loading department data…</p> : intelligence.department_hiring.length === 0 ? <p className="mt-5 text-sm text-muted">No active departments found.</p> : <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{intelligence.department_hiring.map((item) => <Link key={item.department_id} href={`/recruitment?department_id=${item.department_id}`} className="flex items-center justify-between rounded-lg border border-line p-4 hover:border-accent"><span className="text-xs font-medium">{item.department}</span><span className="rounded-full bg-canvas px-2.5 py-1 text-xs font-semibold">{item.open_vacancies}</span></Link>)}</div>}</section>}
    {widgets.includes("vacancy_ageing") && <section style={{ order: widgets.indexOf("vacancy_ageing") }} className="rounded-xl border border-line bg-white p-6 shadow-card"><div><h2 className="text-sm font-semibold">Vacancy ageing</h2><p className="mt-1 text-xs text-muted">Open vacancies ordered from oldest to newest</p></div>{intelligenceError ? <p role="alert" className="mt-5 text-sm text-rose-700">Vacancy ageing data is unavailable.</p> : !intelligence ? <p className="mt-5 text-sm text-muted">Loading vacancy data…</p> : intelligence.vacancy_ageing.length === 0 ? <p className="mt-5 text-sm text-muted">No open vacancies to age.</p> : <div className="mt-5 overflow-x-auto"><table className="w-full text-left"><thead><tr className="border-b border-line text-[10px] uppercase tracking-wide text-muted"><th className="pb-3 font-medium">Vacancy</th><th className="pb-3 font-medium">Department</th><th className="pb-3 text-right font-medium">Age</th><th className="pb-3 text-right font-medium">Applications</th></tr></thead><tbody>{intelligence.vacancy_ageing.map((item) => <tr key={item.vacancy_id} className="border-b border-line last:border-0"><td className="py-3"><Link href="/recruitment" className="text-xs font-medium hover:text-accent">{item.title}</Link></td><td className="py-3 text-xs text-muted">{item.department}</td><td className="py-3 text-right text-xs font-semibold">{item.age_days} days</td><td className="py-3 text-right text-xs text-muted">{item.application_count}</td></tr>)}</tbody></table></div>}</section>}
    {widgets.includes("activity") && <section style={{ order: widgets.indexOf("activity") }} className="rounded-xl border border-line bg-white p-6 shadow-card"><h2 className="text-sm font-semibold">Recent organizational activity</h2><p className="mt-1 text-xs text-muted">Latest recorded audit events</p>{intelligenceError ? <p role="alert" className="mt-5 text-sm text-rose-700">Activity is unavailable.</p> : !intelligence ? <p className="mt-5 text-sm text-muted">Loading activity…</p> : intelligence.recent_activity.length === 0 ? <p className="mt-5 text-sm text-muted">No recent activity has been recorded.</p> : <ul className="mt-4 divide-y divide-line">{intelligence.recent_activity.map((event) => <li key={event.id} className="flex items-center justify-between gap-3 py-3"><span className="text-xs font-medium capitalize">{event.action.replaceAll(".", " · ").replaceAll("_", " ")}</span><time className="shrink-0 text-[11px] text-muted" dateTime={event.created_at}>{new Date(event.created_at).toLocaleString()}</time></li>)}</ul>}</section>}
    <section className="rounded-xl border border-line bg-white p-6 shadow-card">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
        <div><p className="text-[10px] font-semibold uppercase tracking-wider text-accent">Data administration</p><h2 className="mt-1 text-sm font-semibold">Dashboard CRUD</h2><p className="mt-1 text-xs text-muted">Manage approved operational tables without leaving the dashboard.</p></div>
        <select value={crudEntity} onChange={(event) => setCrudEntity(event.target.value)} className="rounded-lg border border-line bg-white px-3 py-2 text-xs"><option value="">Select table</option>{crudEntities.map((entity) => <option key={entity.name} value={entity.name}>{entity.name.replaceAll("_", " ")}</option>)}</select>
      </div>
      {crudError && <p role="alert" className="mt-4 rounded-lg bg-rose-50 p-3 text-xs text-rose-700">{crudError}</p>}
      {crudEntity && <div className="mt-5 grid gap-5 lg:grid-cols-[minmax(0,1fr)_300px]">
        <div className="overflow-x-auto rounded-lg border border-line">
          {crudRows.length === 0 ? <p className="p-8 text-center text-xs text-muted">No records found.</p> : <table className="w-full min-w-[620px] text-left"><thead><tr className="border-b border-line bg-canvas/60 text-[10px] uppercase tracking-wider text-muted"><th className="px-3 py-2 font-semibold">Record</th><th className="px-3 py-2 font-semibold">Fields</th><th className="px-3 py-2 font-semibold">Actions</th></tr></thead><tbody>{crudRows.map((row) => {
            const id = String(row.id ?? "");
            return <tr key={id} className="border-b border-line last:border-0"><td className="px-3 py-3 font-mono text-[10px] text-muted">{id.slice(0, 8)}</td><td className="max-w-[420px] px-3 py-3"><p className="line-clamp-2 text-[10px] text-muted">{Object.entries(row).filter(([key]) => key !== "id").map(([key, value]) => `${key}: ${typeof value === "object" ? JSON.stringify(value) : String(value ?? "")}`).join(" · ")}</p></td><td className="px-3 py-3"><div className="flex gap-2"><button onClick={() => { setCrudEditId(id); setCrudJson(JSON.stringify(Object.fromEntries(Object.entries(row).filter(([key]) => key !== "id")), null, 2)); }} className="rounded border border-line px-2 py-1 text-[10px]">Edit</button>{crudEntities.find((entity) => entity.name === crudEntity)?.can_delete && <button onClick={() => void deleteCrudRecord(id)} className="rounded border border-rose-200 px-2 py-1 text-[10px] text-rose-700">Delete</button>}</div></td></tr>;
          })}</tbody></table>}
        </div>
        <div className="rounded-lg border border-line p-4"><p className="text-[10px] font-semibold uppercase tracking-wider text-muted">{crudEditId ? "Update record" : "Create record"}</p><textarea value={crudJson} onChange={(event) => setCrudJson(event.target.value)} rows={12} spellCheck={false} className="mt-3 w-full rounded-lg border border-line p-3 font-mono text-[10px]"/><div className="mt-3 flex gap-2"><button onClick={() => void saveCrudRecord()} className="flex-1 rounded-lg bg-[#17212b] px-3 py-2 text-xs font-semibold text-white">{crudEditId ? "Update" : "Create"}</button>{crudEditId && <button onClick={() => { setCrudEditId(""); setCrudJson("{}"); }} className="rounded-lg border border-line px-3 py-2 text-xs">Cancel</button>}</div><p className="mt-3 text-[10px] leading-4 text-muted">Only approved operational tables are exposed. Sensitive authentication, secrets and audit internals are protected.</p></div>
      </div>}
    </section>
    </div>
    {agentOpen && <aside className="fixed bottom-5 right-5 z-30 flex h-[520px] w-[380px] max-w-[calc(100vw-40px)] flex-col rounded-xl border border-line bg-white shadow-2xl">
      <div className="flex items-center justify-between border-b border-line px-4 py-3"><div><p className="text-xs font-semibold">Rizz Agents</p><p className="mt-0.5 text-[10px] text-muted">Internal search and workflow assistant</p></div><button onClick={() => setAgentOpen(false)} className="rounded px-2 py-1 text-xs text-muted">Close</button></div>
      <div className="flex-1 overflow-y-auto p-4">
        {agentResponses.length === 0 && <div className="rounded-lg bg-canvas p-3 text-[11px] leading-5 text-muted">Try: “Find mechanical maintenance candidates with five years of experience” or “Show open requirements”.</div>}
        {agentResponses.map((response, index) => <div key={`${response.conversation_id}-${index}`} className="mb-3 rounded-lg border border-line p-3"><p className="text-[10px] font-semibold uppercase tracking-wider text-accent">{response.agent}</p><p className="mt-2 text-xs leading-5">{response.summary}</p>{response.candidates?.map((candidate) => <div key={candidate.id} className="mt-2 rounded bg-canvas p-2"><p className="text-[11px] font-semibold">{candidate.full_name}</p><p className="mt-1 text-[10px] text-muted">{candidate.current_company ?? "Company unverified"} · {candidate.total_experience_months == null ? "Experience unknown" : `${Math.floor(candidate.total_experience_months / 12)} years`}</p></div>)}{response.confirmation_required && <p className="mt-2 rounded bg-amber-50 p-2 text-[10px] text-amber-800">Write operation requires explicit confirmation. No data was changed.</p>}<div className="mt-2 space-y-1">{response.follow_up.map((item) => <p key={item} className="text-[10px] text-muted">• {item}</p>)}</div></div>)}
      </div>
      <form onSubmit={(event) => { event.preventDefault(); void runAgent(); }} className="border-t border-line p-3"><div className="flex gap-2"><input value={agentMessage} onChange={(event) => setAgentMessage(event.target.value)} placeholder="Ask Rizz Agents…" className="min-w-0 flex-1 rounded-lg border border-line px-3 py-2 text-xs"/><button disabled={agentBusy} className="rounded-lg bg-accent px-3 py-2 text-xs font-semibold text-white">{agentBusy ? "..." : "Send"}</button></div></form>
    </aside>}
    {!agentOpen && <button onClick={() => setAgentOpen(true)} className="fixed bottom-5 right-5 z-30 rounded-full bg-[#17212b] px-4 py-3 text-xs font-semibold text-white shadow-xl">Rizz Agents</button>}
  </div>;
}
