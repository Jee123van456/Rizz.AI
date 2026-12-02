"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/providers";

export default function LoginPage() {
  const { login, user, ready, error } = useAuth();
  const router = useRouter();
  const [busy, setBusy] = useState(false);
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
        <p className="mt-8 text-center text-[11px] leading-5 text-muted">Access is managed by your organization administrator. Contact them if you need an account.</p>
      </div>
    </section>
  </main>;
}
