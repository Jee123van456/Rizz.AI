"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useAuth } from "@/components/providers";

const navigation = [
  { href: "/overview", label: "Overview", icon: "◫" },
  { href: "/industrial-talent", label: "Industrial Talent Portal", icon: "⚙" },
  { href: "/candidates", label: "Talent", icon: "◎" },
  { href: "/recruitment", label: "Recruitment", icon: "↗" },
  { href: "/applications", label: "Applications", icon: "▤" },
  { href: "/analytics", label: "Analytics", icon: "⌁" },
];

export function WorkspaceShell({ children }: { children: React.ReactNode }) {
  const { user, ready, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  useEffect(() => { if (ready && !user) router.replace("/login"); }, [ready, user, router]);
  if (!ready || !user) return <div className="grid min-h-screen place-items-center text-sm text-muted">Loading your workspace…</div>;
  return <div className="min-h-screen md:flex">
    <aside className="flex w-full flex-col bg-[#17212b] px-5 py-6 text-white md:fixed md:inset-y-0 md:w-[248px]">
      <Link href="/overview" className="mb-10 flex items-center gap-3 px-2">
        <span className="grid h-9 w-9 place-items-center rounded-xl bg-accent text-lg font-bold">R</span>
        <span><strong className="block text-[17px] tracking-tight">rizz<span className="text-emerald-400">.ai</span></strong><small className="text-[10px] uppercase tracking-[.2em] text-slate-400">Talent intelligence</small></span>
      </Link>
      <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[.18em] text-slate-500">Workspace</p>
      <nav className="flex gap-1 overflow-x-auto md:flex-col">
        {navigation.map((item) => <Link key={item.href} href={item.href} className={`flex min-w-fit items-center gap-3 rounded-lg px-3 py-2.5 text-[13px] transition ${pathname === item.href ? "bg-white/10 text-white" : "text-slate-400 hover:bg-white/5 hover:text-white"}`}>
          <span className="w-4 text-center text-base">{item.icon}</span>{item.label}
        </Link>)}
      </nav>
      <div className="mt-auto hidden rounded-xl border border-white/10 bg-white/[.04] p-4 md:block">
        <p className="text-xs font-semibold">Intelligence behind every decision.</p>
        <p className="mt-2 text-[11px] leading-5 text-slate-400">Evidence-led talent workflows for your team.</p>
      </div>
    </aside>
    <div className="min-w-0 flex-1 md:ml-[248px]">
      <header className="sticky top-0 z-10 flex h-[68px] items-center justify-between border-b border-line bg-white/90 px-5 backdrop-blur md:px-10">
        <span className="text-xs text-muted">Talent intelligence <span className="mx-2 text-slate-300">/</span> <span className="font-medium capitalize text-ink">{pathname.split("/")[1]}</span></span>
        <div className="flex items-center gap-3">
          <div className="hidden text-right sm:block"><p className="text-xs font-semibold">{user.full_name}</p><p className="text-[11px] text-muted">{user.email}</p></div>
          <button onClick={() => void logout().then(() => router.replace("/login"))} className="rounded-lg border border-line px-3 py-2 text-xs font-medium text-muted hover:bg-canvas">Sign out</button>
        </div>
      </header>
      <main className="mx-auto max-w-[1440px] p-5 md:p-10">{children}</main>
    </div>
  </div>;
}
