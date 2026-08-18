"use client";

import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { useLiveEvents } from "@/hooks/useLiveEvents";
import { severityDot } from "@/lib/severity";
import { formatRelativeTime, cn } from "@/lib/utils";
import { Terminal } from "lucide-react";

export function EventsConsole() {
  const { events, state } = useLiveEvents();

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-1.5">
          <Terminal className="h-3 w-3" /> Live Security Events
        </CardTitle>
        <span className="font-mono text-[10px] uppercase tracking-wider text-faint">
          /ws/events · {state}
        </span>
      </CardHeader>
      <CardContent className="crt-scan h-[340px] overflow-y-auto p-0">
        {events.length === 0 ? (
          <div className="flex h-full items-center justify-center">
            <p className="font-mono text-[11px] text-faint">
              {state === "open" ? "Awaiting events…" : "Waiting for backend connection…"}
            </p>
          </div>
        ) : (
          <ul className="divide-y divide-hairline">
            {events.map((e) => (
              <li key={e.id} className="flex items-start gap-2.5 px-4 py-2 animate-count-in">
                <span className={cn("mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full", severityDot[e.severity])} />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[10px] font-medium uppercase tracking-wider text-ink">
                      {e.type.replace(/_/g, " ")}
                    </span>
                    <span className="shrink-0 font-mono text-[9px] text-faint">
                      {formatRelativeTime(e.timestamp)}
                    </span>
                  </div>
                  <p className="truncate font-mono text-[10px] text-muted">
                    {e.message}
                    {e.asset_name ? ` — ${e.asset_name}` : ""}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
