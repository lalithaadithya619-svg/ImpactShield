"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutGrid,
  Server,
  Network,
  ShieldAlert,
  Gauge,
  LifeBuoy,
  ClipboardCheck,
  ScrollText,
  BrainCircuit,
  PlaySquare,
  ShieldCheck,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/", label: "Overview", icon: LayoutGrid },
  { href: "/assets", label: "Assets", icon: Server },
  { href: "/network", label: "Network", icon: Network },
  { href: "/incidents", label: "Incidents", icon: ShieldAlert },
  { href: "/risk", label: "Risk Intel", icon: Gauge },
  { href: "/recovery", label: "Recovery", icon: LifeBuoy },
  { href: "/assessment", label: "Assessment", icon: ClipboardCheck },
  { href: "/audit", label: "Audit Log", icon: ScrollText },
  { href: "/ai", label: "AI Analyst", icon: BrainCircuit },
  { href: "/demo", label: "Demo Control", icon: PlaySquare },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="fixed inset-y-0 left-0 z-40 flex w-[220px] flex-col border-r border-hairline bg-void/95">
      <div className="flex h-14 items-center gap-2 border-b border-hairline px-4">
        <ShieldCheck className="h-4 w-4 text-signal-info" />
        <div className="leading-tight">
          <p className="font-display text-[13px] font-semibold tracking-tight text-ink">
            RansomShield
          </p>
          <p className="font-mono text-[9px] uppercase tracking-[0.16em] text-faint">
            Cyber Resilience
          </p>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto py-3">
        {NAV.map((item) => {
          const active = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "group relative flex items-center gap-2.5 px-4 py-2 font-mono text-[11px] uppercase tracking-wider transition-colors",
                active ? "text-signal-info" : "text-muted hover:text-ink"
              )}
            >
              {active && (
                <span className="absolute left-0 top-0 h-full w-[2px] bg-signal-info shadow-scan" />
              )}
              <Icon className="h-3.5 w-3.5 shrink-0" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-hairline p-3">
        <p className="font-mono text-[9px] uppercase tracking-[0.14em] text-faint">
          Layer 3 · Frontend
        </p>
        <p className="mt-0.5 font-mono text-[9px] text-faint/70">
          Renders backend state only
        </p>
      </div>
    </aside>
  );
}
