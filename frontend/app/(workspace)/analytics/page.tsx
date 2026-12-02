"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/components/providers";

type Summary = { definitions: Record<string, string>; total_candidates: number; active_vacancies: number; total_applications: number; shortlisted: number; hired: number; pipeline: Record<string, number> };
export default function AnalyticsPage() {
  const { api } = useAuth();
  const [summary, setSummary] = useState<Summary | null>(null);
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    const params = new URLSearchParams(); if (from) params.set("date_from", from); if (to) params.set("date_to", to);
    void api<Summary>(`/api/dashboard?${params}`).then((data) => { if (active) { setSummary(data); setError(""); } }).catch((reason: Error) => { if (active) setError(reason.message); });
    return () => { active = false; };
  }, [api, from, to]);
  async function exportReport() {
    try { const text = await api<string>("/api/analytics/applications.csv"); const blob = new Blob([text], { type: "text/csv" }); const link = document.createElement("a"); link.href = URL.createObjectURL(blob); link.download = "applications.csv"; link.click(); URL.revokeObjectURL(link.href); }
    catch (reason) { setError((reason as Error).message); }
  }
  const metricRows = summary ? [["Candidates", summary.total_candidates, "total_candidates"], ["Open vacancies", summary.active_vacancies, "active_vacancies"], ["Applications", summary.total_applications, "total_applications"], ["Shortlisted", summary.shortlisted, "shortlisted"], ["Hired", summary.hired, "hired"]] as const : [];
  return <div>
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="text-xs font-medium text-accent">Rizz Analytics</p><h1 className="mt-2 text-3xl font-semibold tracking-tight">Recruitment analytics</h1><p className="mt-2 text-sm text-muted">Metrics calculated from recorded candidate, vacancy, and application data.</p></div><div className="flex flex-wrap gap-2"><input type="date" aria-label="From date" value={from} onChange={(e) => setFrom(e.target.value)} className="rounded-lg border border-line bg-white px-3 py-2 text-xs"/><input type="date" aria-label="To date" value={to} onChange={(e) => setTo(e.target.value)} className="rounded-lg border border-line bg-white px-3 py-2 text-xs"/><button onClick={() => void exportReport()} className="rounded-lg bg-[#17212b] px-3 py-2 text-xs font-medium text-white">Export CSV</button></div></div>
    {error && <p role="alert" className="mt-5 rounded-lg bg-rose-50 p-3 text-xs text-rose-700">{error}</p>}
    <section className="mt-7 overflow-hidden rounded-xl border border-line bg-white shadow-card"><table className="w-full text-left"><thead><tr className="border-b border-line bg-canvas/60 text-[10px] uppercase tracking-wider text-muted"><th className="px-5 py-3 font-semibold">Metric</th><th className="px-4 py-3 font-semibold">Value</th><th className="px-5 py-3 font-semibold">Definition</th></tr></thead><tbody>{summary ? metricRows.map(([label, value, key]) => <tr key={key} className="border-b border-line last:border-0"><td className="px-5 py-4 text-xs font-semibold">{label}</td><td className="px-4 py-4 text-sm font-semibold">{value}</td><td className="px-5 py-4 text-xs leading-5 text-muted">{summary.definitions[key]}</td></tr>) : <tr><td colSpan={3} className="px-5 py-12 text-center text-sm text-muted">{error ? "Analytics could not be loaded." : "Loading metrics…"}</td></tr>}</tbody></table></section>
    <p className="mt-4 text-[11px] text-muted">Time-to-hire, source effectiveness, recruiter productivity, and plant-level breakdowns are not yet available in the underlying data.</p>
  </div>;
}
