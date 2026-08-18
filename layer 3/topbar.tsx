"use client";

import { useEffect, useState } from "react";
import { cn } from "@/lib/utils";
import type { ConnectionState } from "@/hooks/useLiveEvents";

function LiveClock() {
  const [now, setNow] = useState<Date | null>(null);
  useEffect(() => {
    setNow(new Date());
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  if (!now) return <span className="font-mono text-[11px] text-faint">--:--:--</span>;
  return (
    <span className="font-mono text-[11px] text-muted text-tabular">
      {now.toISOString().slice(11, 19)} UTC
    </span>
  );
}

const stateMeta: Record<ConnectionState, { label: string; className: string }> = {
  connecting: { label: "Connecting", className: "bg-signal-warn animate-pulse" },
  open: { label: "Live", className: "bg-signal-safe" },
  closed: { label: "Reconnecting", className: "bg-signal-warn animate-pulse" },
  error: { label: "Offline", className: "bg-signal-crit" },
};

export function TopBar({
  title,
  subtitle,
  wsState,
}: {
  title: string;
  subtitle?: string;
  wsState?: ConnectionState;
}) {
  const meta = wsState ? stateMeta[wsState] : null;
  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-hairline bg-void/90 px-6 backdrop-blur">
      <div>
        <h1 className="font-display text-sm font-semibold tracking-tight text-ink">{title}</h1>
        {subtitle && <p className="font-mono text-[10px] uppercase tracking-wider text-faint">{subtitle}</p>}
      </div>
      <div className="flex items-center gap-4">
        {meta && (
          <div className="flex items-center gap-1.5">
            <span className={cn("h-1.5 w-1.5 rounded-full", meta.className)} />
            <span className="font-mono text-[10px] uppercase tracking-wider text-muted">
              {meta.label}
            </span>
          </div>
        )}
        <LiveClock />
      </div>
    </header>
  );
}
