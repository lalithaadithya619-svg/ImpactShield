import { cn, formatRelativeTime } from "@/lib/utils";
import type { IncidentStage, IncidentTimelineEntry } from "@/lib/types";
import { Check } from "lucide-react";

const STAGES: IncidentStage[] = [
  "NORMAL",
  "ANOMALY",
  "DETECTION",
  "CRITICAL",
  "BLAST_RADIUS",
  "CONTAINMENT",
  "RECOVERY",
];

export function IncidentTimeline({ timeline }: { timeline: IncidentTimelineEntry[] }) {
  const reached = new Set(timeline.map((t) => t.stage));
  const currentIndex = timeline.length
    ? STAGES.indexOf(timeline[timeline.length - 1].stage)
    : -1;
  const entryFor = (s: IncidentStage) => timeline.find((t) => t.stage === s);

  return (
    <div className="flex flex-col">
      {STAGES.map((stage, i) => {
        const done = reached.has(stage) && i <= currentIndex;
        const active = i === currentIndex;
        const entry = entryFor(stage);
        const isLast = i === STAGES.length - 1;
        return (
          <div key={stage} className="flex gap-3">
            <div className="flex flex-col items-center">
              <div
                className={cn(
                  "flex h-5 w-5 shrink-0 items-center justify-center rounded-full border font-mono text-[9px]",
                  done
                    ? active
                      ? "border-signal-crit bg-signal-crit/20 text-signal-crit animate-pulse-ring"
                      : "border-signal-safe bg-signal-safe/15 text-signal-safe"
                    : "border-hairline-bright bg-panel text-faint"
                )}
              >
                {done ? <Check className="h-3 w-3" /> : i + 1}
              </div>
              {!isLast && (
                <div className={cn("w-px flex-1 min-h-[22px]", done ? "bg-signal-safe/40" : "bg-hairline")} />
              )}
            </div>
            <div className="pb-5">
              <p
                className={cn(
                  "font-mono text-[11px] font-medium uppercase tracking-wider",
                  done ? "text-ink" : "text-faint"
                )}
              >
                {stage.replace(/_/g, " ")}
              </p>
              {entry && (
                <p className="font-mono text-[10px] text-muted">
                  {formatRelativeTime(entry.timestamp)}
                  {entry.note ? ` — ${entry.note}` : ""}
                </p>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
