"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, ClipboardList, Gauge, Radar } from "lucide-react";

const navItems = [
  { href: "/scanner", label: "Scanner", icon: Radar },
  { href: "/positions", label: "Positions", icon: Activity },
  { href: "/risk", label: "Risk", icon: Gauge },
  { href: "/audit-log", label: "Audit Log", icon: ClipboardList }
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="min-h-screen">
      <header className="border-b border-line bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-4 sm:px-6 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-ink">SPX Spread Trader</h1>
            <p className="mt-1 text-sm text-slate-600">Paper-first bull put spread scanner</p>
          </div>
          <nav className="flex flex-wrap gap-2">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`inline-flex items-center gap-2 rounded-md border px-3 py-2 text-sm font-medium transition ${
                    active
                      ? "border-pine bg-pine text-white"
                      : "border-line bg-white text-ink hover:border-cobalt hover:text-cobalt"
                  }`}
                >
                  <Icon aria-hidden className="h-4 w-4" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">{children}</main>
    </div>
  );
}

