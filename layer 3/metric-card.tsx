import { cn } from "@/lib/utils";
import { AnimatedNumber } from "./animated-number";
import type { LucideIcon } from "lucide-react";

type Tone = "safe" | "info" | "warn" | "crit" | "neutral";

const toneText: Record<Tone, string> = {
  safe: "text-signal-safe",
  info: "text-signal-info",
  warn: "text-signal-warn",
  crit: "text-signal-crit",
  neutral: "text-ink",
};

export function MetricCard({
  label,
  value,
  suffix = "",
  tone = "neutral",
  icon: Icon,
  hint,
  decimals = 0,
}: {
  label: string;
  value: number;
  suffix?: string;
  tone?: Tone;
  icon?: LucideIcon;
  hint?: string;
  decimals?: number;
}) {
  return (
    <div className="flex flex-col justify-between rounded-md border border-hairline bg-panel/80 p-4">
      <div className="flex items-center justify-between">
        <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted">{label}</span>
        {Icon && <Icon className={cn("h-3.5 w-3.5", toneText[tone])} />}
      </div>
      <div className={cn("mt-3 font-display text-[28px] font-semibold leading-none", toneText[tone])}>
        <AnimatedNumber value={value} decimals={decimals} suffix={suffix} />
      </div>
      {hint && <p className="mt-2 font-mono text-[10px] text-faint">{hint}</p>}
    </div>
  );
}
