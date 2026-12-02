"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useAuth } from "@/components/providers";

type Candidate = { id: string; full_name: string; email: string | null; phone: string | null; current_company: string | null; total_experience_months: number | null; highest_qualification: string | null; created_at: string };
type Resume = { id: string; original_filename: string; mime_type: string; version_number: number; processing_status: string; uploaded_at: string };
type ExtractedField = { value: string | null; confidence: number; source_reference: string | null; requires_human_verification: boolean };
type Processing = { status: string; extracted_data: { fields?: Record<string, ExtractedField>; skills?: { name: string; confidence: number; source_reference: string }[]; warnings?: string[] } | null };
const initialForm = { full_name: "", email: "", phone: "", current_company: "", total_experience_months: "", highest_qualification: "", source: "" };

export default function CandidatesPage() {
  const { api } = useAuth();
  const [rows, setRows] = useState<Candidate[]>([]);
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [form, setForm] = useState(initialForm);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const [resumeRows, setResumeRows] = useState<Record<string, Resume[]>>({});
  const [processing, setProcessing] = useState<Record<string, Processing>>({});
  const [uploadingId, setUploadingId] = useState<string | null>(null);
  const load = useCallback(async () => {
    setLoading(true); setError("");
    try { const params = new URLSearchParams({ page: String(page), page_size: "25" }); if (query.trim()) params.set("q", query.trim()); setRows(await api<Candidate[]>(`/api/candidates?${params}`)); }
    catch (reason) { setError((reason as Error).message); }
    finally { setLoading(false); }
  }, [api, page, query]);
  useEffect(() => {
    let active = true;
    const params = new URLSearchParams({ page: String(page), page_size: "25" });
    if (query.trim()) params.set("q", query.trim());
    void api<Candidate[]>(`/api/candidates?${params}`).then((data) => { if (active) { setRows(data); setError(""); } })
      .catch((reason: Error) => { if (active) setError(reason.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [api, page, query]);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setSaving(true); setError(""); setNotice("");
    try {
      await api<Candidate>("/api/candidates", { method: "POST", body: JSON.stringify({ ...form, total_experience_months: form.total_experience_months ? Number(form.total_experience_months) : null, email: form.email || null, phone: form.phone || null }) });
      setForm(initialForm); setNotice("Candidate profile created."); setPage(1); await load();
    } catch (reason) { setError((reason as Error).message); }
    finally { setSaving(false); }
  }
  async function loadResumes(candidateId: string) {
    try { const result = await api<Resume[]>(`/api/candidates/${candidateId}/resumes`); setResumeRows((current) => ({ ...current, [candidateId]: result })); }
    catch (reason) { setError((reason as Error).message); }
  }
  async function uploadResume(candidateId: string, file: File | undefined) {
    if (!file) return;
    setUploadingId(candidateId); setError(""); setNotice("");
    try {
      const payload = new FormData(); payload.append("file", file);
      await api(`/api/candidates/${candidateId}/resumes`, { method: "POST", body: payload });
      setNotice(`Uploaded ${file.name}; parsing is running in the background.`);
      await loadResumes(candidateId);
    } catch (reason) { setError((reason as Error).message); }
    finally { setUploadingId(null); }
  }
  async function inspectResume(resumeId: string) {
    try { const result = await api<Processing>(`/api/resumes/${resumeId}/processing`); setProcessing((current) => ({ ...current, [resumeId]: result })); }
    catch (reason) { setError((reason as Error).message); }
  }
  async function downloadResume(resumeId: string) {
    try {
      const blob = await api<Blob>(`/api/resumes/${resumeId}/download`);
      const resume = Object.values(resumeRows).flat().find((item) => item.id === resumeId);
      const extension = resume?.mime_type === "application/pdf" ? ".pdf" : ".docx";
      const url = URL.createObjectURL(blob); const link = document.createElement("a"); link.href = url; link.download = `resume-${resumeId}${extension}`; link.click(); URL.revokeObjectURL(url);
    } catch (reason) { setError((reason as Error).message); }
  }
  async function previewResume(resumeId: string) {
    const viewer = window.open("about:blank", "_blank");
    try {
      const blob = await api<Blob>(`/api/resumes/${resumeId}/preview`);
      const url = URL.createObjectURL(blob);
      if (!viewer) {
        const link = document.createElement("a"); link.href = url; link.download = `resume-${resumeId}`; link.click(); URL.revokeObjectURL(url); return;
      }
      viewer.location.href = url;
      window.setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch (reason) { viewer?.close(); setError((reason as Error).message); }
  }
  async function applyVerifiedExtraction(candidate: Candidate, resumeId: string) {
    const fields = processing[resumeId]?.extracted_data?.fields;
    if (!fields || !window.confirm("Confirm that you have checked these suggestions against the source resume before applying them.")) return;
    const patch: Record<string, string | number> = {};
    if (fields.full_name?.value) patch.full_name = fields.full_name.value;
    if (fields.email?.value) patch.email = fields.email.value;
    if (fields.phone?.value) patch.phone = fields.phone.value;
    if (fields.experience_months?.value && Number.isFinite(Number(fields.experience_months.value))) patch.total_experience_months = Number(fields.experience_months.value);
    if (fields.education?.value) patch.highest_qualification = fields.education.value;
    if (!Object.keys(patch).length) return;
    try { await api(`/api/candidates/${candidate.id}`, { method: "PATCH", body: JSON.stringify(patch) }); setNotice("Verified resume fields applied to the candidate profile."); await load(); }
    catch (reason) { setError((reason as Error).message); }
  }
  return <div>
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="text-xs font-medium text-accent">Rizz Talent</p><h1 className="mt-2 text-3xl font-semibold tracking-tight">Candidate directory</h1><p className="mt-2 text-sm text-muted">Search and maintain your organization’s candidate profiles.</p></div><span className="rounded-full border border-line bg-white px-3 py-1.5 text-[11px] text-muted">Organization-scoped records</span></div>
    <div className="mt-7 grid gap-5 xl:grid-cols-[minmax(0,1.5fr)_minmax(300px,.7fr)]">
      <section className="rounded-xl border border-line bg-white shadow-card"><div className="flex flex-col gap-3 border-b border-line p-5 sm:flex-row sm:items-center sm:justify-between"><div><h2 className="text-sm font-semibold">All candidates</h2><p className="mt-1 text-xs text-muted">Search by name, email, or current company.</p></div><input aria-label="Search candidates" value={query} onChange={(e) => { setPage(1); setQuery(e.target.value); }} placeholder="Search candidates…" className="w-full rounded-lg border border-line px-3 py-2 text-xs sm:w-56"/></div>
        {error && <p role="alert" className="mx-5 mt-4 rounded-lg bg-rose-50 p-3 text-xs text-rose-700">{error}</p>}
        <div className="overflow-x-auto"><table className="w-full min-w-[760px] text-left"><thead><tr className="border-b border-line bg-canvas/60 text-[10px] uppercase tracking-wider text-muted"><th className="px-5 py-3 font-semibold">Candidate</th><th className="px-4 py-3 font-semibold">Company</th><th className="px-4 py-3 font-semibold">Experience</th><th className="px-4 py-3 font-semibold">Education</th><th className="px-5 py-3 font-semibold">Added</th><th className="px-5 py-3 font-semibold">Resume</th></tr></thead><tbody>
          {loading ? <tr><td colSpan={6} className="px-5 py-12 text-center text-sm text-muted">Loading candidates…</td></tr> : rows.length === 0 ? <tr><td colSpan={6} className="px-5 py-12 text-center"><p className="text-sm font-medium">No candidate profiles found</p><p className="mt-1 text-xs text-muted">Create a profile or adjust your search.</p></td></tr> : rows.map((candidate) => <tr key={candidate.id} className="border-b border-line last:border-0 hover:bg-canvas/50"><td className="px-5 py-4"><p className="text-xs font-semibold">{candidate.full_name}</p><p className="mt-1 text-[11px] text-muted">{candidate.email ?? candidate.phone ?? "No contact details"}</p></td><td className="px-4 py-4 text-xs text-muted">{candidate.current_company ?? "—"}</td><td className="px-4 py-4 text-xs text-muted">{candidate.total_experience_months == null ? "—" : `${Math.floor(candidate.total_experience_months / 12)}y ${candidate.total_experience_months % 12}m`}</td><td className="px-4 py-4 text-xs text-muted">{candidate.highest_qualification ?? "—"}</td><td className="px-5 py-4 text-xs text-muted">{new Date(candidate.created_at).toLocaleDateString()}</td><td className="px-5 py-4"><label className="inline-flex cursor-pointer rounded-lg border border-line px-2.5 py-1.5 text-[10px] font-medium hover:bg-canvas">{uploadingId === candidate.id ? "Uploading…" : "Upload PDF/DOCX"}<input type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" className="sr-only" disabled={uploadingId === candidate.id} onChange={(event) => { void uploadResume(candidate.id, event.target.files?.[0]); event.currentTarget.value = ""; }}/></label><button className="ml-2 text-[10px] font-medium text-accent" onClick={() => void loadResumes(candidate.id)}>Documents</button>
            {resumeRows[candidate.id]?.map((resume) => <div key={resume.id} className="mt-2 rounded-md bg-canvas p-2"><p className="max-w-[180px] truncate text-[10px] font-medium" title={resume.original_filename}>v{resume.version_number} · {resume.processing_status}</p><div className="mt-1 flex gap-2">{resume.mime_type === "application/pdf" && <button onClick={() => void previewResume(resume.id)} className="text-[10px] text-accent">Preview</button>}<button onClick={() => void downloadResume(resume.id)} className="text-[10px] text-accent">Download</button><button onClick={() => void inspectResume(resume.id)} className="text-[10px] text-accent">Review parse</button></div>{processing[resume.id] && <div className="mt-2 max-w-[230px] border-t border-line pt-2"><p className="text-[10px] font-semibold capitalize">{processing[resume.id].status.replaceAll("_", " ")}</p>{processing[resume.id].extracted_data?.warnings?.map((warning) => <p key={warning} className="mt-1 text-[9px] leading-4 text-muted">{warning}</p>)}{Object.entries(processing[resume.id].extracted_data?.fields ?? {}).map(([key, value]) => <p key={key} className="mt-1 break-words text-[10px] text-muted"><span className="capitalize">{key.replaceAll("_", " ")}</span>: {value.value ?? "No evidence found"} {value.value && <span>({Math.round(value.confidence * 100)}% · {value.source_reference})</span>}</p>)}{processing[resume.id].extracted_data?.fields && <button onClick={() => void applyVerifiedExtraction(candidate, resume.id)} className="mt-2 rounded bg-accent px-2 py-1 text-[9px] font-semibold text-white">Apply after review</button>}</div>}</div>)}
          </td></tr>)}
        </tbody></table></div>
        <div className="flex items-center justify-between border-t border-line px-5 py-3"><span className="text-[11px] text-muted">Page {page} · 25 profiles per page</span><div className="flex gap-2"><button disabled={page <= 1 || loading} onClick={() => setPage((current) => current - 1)} className="rounded-md border border-line px-3 py-1.5 text-xs disabled:opacity-40">Previous</button><button disabled={rows.length < 25 || loading} onClick={() => setPage((current) => current + 1)} className="rounded-md border border-line px-3 py-1.5 text-xs disabled:opacity-40">Next</button></div></div>
      </section>
      <section className="h-fit rounded-xl border border-line bg-white p-5 shadow-card"><div className="mb-5"><p className="text-[10px] font-semibold uppercase tracking-[.15em] text-accent">New profile</p><h2 className="mt-1 text-sm font-semibold">Add a candidate</h2><p className="mt-1 text-xs text-muted">Contact and experience details are optional where marked.</p></div>
        {notice && <p role="status" className="mb-4 rounded-lg bg-emerald-50 p-3 text-xs text-emerald-800">{notice}</p>}
        <form onSubmit={submit} className="space-y-3">{([ ["full_name", "Full name", true], ["email", "Email", false], ["phone", "Phone", false], ["current_company", "Current company", false], ["total_experience_months", "Experience (months)", false], ["highest_qualification", "Highest qualification", false], ["source", "Candidate source", false] ] as const).map(([key, label, required]) => <label key={key} className="block"><span className="mb-1.5 block text-[11px] font-medium">{label}{required ? " *" : ""}</span><input required={required} type={key === "total_experience_months" ? "number" : "text"} min={key === "total_experience_months" ? 0 : undefined} value={form[key]} onChange={(e) => setForm((current) => ({ ...current, [key]: e.target.value }))} className="w-full rounded-lg border border-line px-3 py-2.5 text-xs"/></label>)}
          <button disabled={saving} className="mt-2 w-full rounded-lg bg-[#17212b] px-4 py-2.5 text-xs font-semibold text-white disabled:opacity-60">{saving ? "Saving…" : "Create profile"}</button>
        </form>
      </section>
    </div>
  </div>;
}
