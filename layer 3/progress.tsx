import { cn } from "@/lib/utils";

export function Progress({
  value,
  className,
  barClassName,
}: {
  value: number;
  className?: string;
  barClassName?: string;
}) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div className={cn("h-1.5 w-full overflow-hidden rounded-full bg-panel-raised", className)}>
      <div
        className={cn("h-full rounded-full bg-signal-info transition-all duration-700", barClassName)}
        style={{ width: `${clamped}%` }}
      />
    </div>
  );
}
