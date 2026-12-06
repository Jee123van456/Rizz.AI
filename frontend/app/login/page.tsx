"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/providers";

export default function LoginPage() {
  const { login, register, user, ready, error } = useAuth();
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [registerOpen, setRegisterOpen] = useState(false);
  const [registerBusy, setRegisterBusy] = useState(false);
  const [registerError, setRegisterError] = useState<string | null>(null);
  useEffect(() => { if (ready && user) router.replace("/overview"); }, [ready, user, router]);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    const data = new FormData(event.currentTarget);
    try {
      await login({ organization_code: String(data.get("organization_code")), email: String(data.get("email")), password: String(data.get("password")) });
      router.replace("/overview");
    } catch {
      setBusy(false);
    }
  }
  async function submitRegistration(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setRegisterBusy(true);
    setRegisterError(null);
    const data = new FormData(event.currentTarget);
    const password = String(data.get("register_password"));
    if (password !== String(data.get("register_password_confirm"))) {
      setRegisterError("Passwords do not match.");
      setRegisterBusy(false);
      return;
    }
    try {
      await register({
        organization_name: String(data.get("organization_name")),
        organization_code: String(data.get("register_organization_code")),
        full_name: String(data.get("full_name")),
        email: String(data.get("register_email")),
        password,
      });
      router.replace("/overview");
    } catch (registrationError) {
      setRegisterError(registrationError instanceof Error ? registrationError.message : "Unable to create your account.");
      setRegisterBusy(false);
    }
  }
  return <main className="grid min-h-screen bg-white lg:grid-cols-[1.05fr_.95fr]">
    <section className="relative hidden overflow-hidden bg-[#17212b] p-14 text-white lg:flex lg:flex-col lg:justify-between">
      <div className="flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-xl bg-accent text-xl font-bold">R</span><strong className="text-xl">rizz<span className="text-emerald-400">.ai</span></strong></div>
      <div className="relative z-10 max-w-xl pb-14"><p className="mb-5 text-xs font-semibold uppercase tracking-[.24em] text-emerald-300">Enterprise talent intelligence</p><h1 className="text-5xl font-semibold leading-[1.12] tracking-tight">Intelligence behind every talent decision.</h1><p className="mt-6 max-w-md text-sm leading-7 text-slate-300">Bring candidate insight and recruitment work together in one considered workspace.</p></div>
      <div className="absolute -bottom-36 -right-32 h-[500px] w-[500px] rounded-full border border-white/[.07]"/><div className="absolute -bottom-20 -right-16 h-[360px] w-[360px] rounded-full border border-white/[.07]"/>
      <span className="text-xs text-slate-500">Private workspace · Secure access</span>
    </section>
    <section className="flex items-center justify-center px-6 py-14">
      <div className="w-full max-w-[400px]">
        <div className="mb-10 lg:hidden"><span className="font-bold text-ink">rizz<span className="text-accent">.ai</span></span></div>
        <p className="text-xs font-semibold uppercase tracking-[.18em] text-accent">Welcome back</p><h2 className="mt-3 text-3xl font-semibold tracking-tight">Sign in to your workspace</h2><p className="mt-2 text-sm text-muted">Use your individual organization account.</p>
        <form className="mt-9 space-y-5" onSubmit={submit}>
          <label className="block"><span className="mb-2 block text-xs font-semibold">Organization code</span><input required name="organization_code" autoComplete="organization" className="w-full rounded-lg border border-line bg-white px-3.5 py-3 text-sm outline-none focus:border-accent" placeholder="e.g. ACME"/></label>
          <label className="block"><span className="mb-2 block text-xs font-semibold">Work email</span><input required name="email" type="email" autoComplete="username" className="w-full rounded-lg border border-line bg-white px-3.5 py-3 text-sm outline-none focus:border-accent" placeholder="you@company.com"/></label>
          <label className="block"><span className="mb-2 block text-xs font-semibold">Password</span><input required name="password" type="password" autoComplete="current-password" className="w-full rounded-lg border border-line bg-white px-3.5 py-3 text-sm outline-none focus:border-accent" placeholder="Enter your password"/></label>
          {error && <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2.5 text-xs text-rose-700">{error}</p>}
          <button disabled={busy} className="w-full rounded-lg bg-[#17212b] px-4 py-3 text-sm font-semibold text-white transition hover:bg-[#263644] disabled:opacity-60">{busy ? "Signing in…" : "Sign in"}</button>
        </form>
        <div className="mt-8 text-center text-[11px] leading-5 text-muted">
          <p>Access is managed by your organization administrator.</p>
          <button type="button" onClick={() => { setRegisterError(null); setRegisterOpen(true); }} className="mt-2 font-semibold text-accent hover:underline">Create a new organization account</button>
        </div>
      </div>
    </section>
    {registerOpen && <div className="fixed inset-0 z-50 grid place-items-center bg-[#17212b]/60 px-5 py-8" role="dialog" aria-modal="true" aria-labelledby="create-account-title">
      <div className="max-h-full w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-7 shadow-2xl">
        <div className="flex items-start justify-between gap-5">
          <div><p className="text-xs font-semibold uppercase tracking-[.18em] text-accent">Get started</p><h2 id="create-account-title" className="mt-2 text-2xl font-semibold tracking-tight">Create your workspace</h2><p className="mt-2 text-sm text-muted">Set up your organization and become its first administrator.</p></div>
          <button type="button" aria-label="Close create account dialog" onClick={() => setRegisterOpen(false)} className="rounded-lg px-2 py-1 text-2xl leading-none text-muted hover:bg-slate-100">×</button>
        </div>
        <form className="mt-7 space-y-4" onSubmit={submitRegistration}>
          <label className="block"><span className="mb-2 block text-xs font-semibold">Organization name</span><input required name="organization_name" autoComplete="organization" className="w-full rounded-lg border border-line bg-white px-3.5 py-3 text-sm outline-none focus:border-accent" placeholder="Acme Industrial" /></label>
          <label className="block"><span className="mb-2 block text-xs font-semibold">Organization code</span><input required name="register_organization_code" pattern="[A-Za-z0-9_-]+" title="Use letters, numbers, underscores, or hyphens" autoComplete="off" className="w-full rounded-lg border border-line bg-white px-3.5 py-3 text-sm uppercase outline-none focus:border-accent" placeholder="ACME" /></label>
          <label className="block"><span className="mb-2 block text-xs font-semibold">Your full name</span><input required name="full_name" autoComplete="name" className="w-full rounded-lg border border-line bg-white px-3.5 py-3 text-sm outline-none focus:border-accent" placeholder="Alex Morgan" /></label>
          <label className="block"><span className="mb-2 block text-xs font-semibold">Work email</span><input required name="register_email" type="email" autoComplete="email" className="w-full rounded-lg border border-line bg-white px-3.5 py-3 text-sm outline-none focus:border-accent" placeholder="you@company.com" /></label>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block"><span className="mb-2 block text-xs font-semibold">Password</span><input required minLength={12} name="register_password" type="password" autoComplete="new-password" className="w-full rounded-lg border border-line bg-white px-3.5 py-3 text-sm outline-none focus:border-accent" placeholder="12+ characters" /></label>
            <label className="block"><span className="mb-2 block text-xs font-semibold">Confirm password</span><input required minLength={12} name="register_password_confirm" type="password" autoComplete="new-password" className="w-full rounded-lg border border-line bg-white px-3.5 py-3 text-sm outline-none focus:border-accent" placeholder="Repeat password" /></label>
          </div>
          {registerError && <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2.5 text-xs text-rose-700">{registerError}</p>}
          <button disabled={registerBusy} className="w-full rounded-lg bg-[#17212b] px-4 py-3 text-sm font-semibold text-white transition hover:bg-[#263644] disabled:opacity-60">{registerBusy ? "Creating account…" : "Create account"}</button>
        </form>
      </div>
    </div>}
  </main>;
}
