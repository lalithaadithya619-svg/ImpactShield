import { cn } from "@/lib/utils";
import { forwardRef, type ButtonHTMLAttributes } from "react";

type Variant = "default" | "outline" | "ghost" | "danger" | "safe";
type Size = "sm" | "md";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
}

const variants: Record<Variant, string> = {
  default: "bg-signal-info/15 text-signal-info border-signal-info/40 hover:bg-signal-info/25",
  outline: "bg-transparent text-ink border-hairline-bright hover:bg-panel-raised",
  ghost: "bg-transparent text-muted border-transparent hover:text-ink hover:bg-panel-raised",
  danger: "bg-signal-crit/15 text-signal-crit border-signal-crit/40 hover:bg-signal-crit/25",
  safe: "bg-signal-safe/15 text-signal-safe border-signal-safe/40 hover:bg-signal-safe/25",
};

const sizes: Record<Size, string> = {
  sm: "h-7 px-2.5 text-[11px]",
  md: "h-9 px-3.5 text-xs",
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "default", size = "md", ...props }, ref) => (
    <button
      ref={ref}
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-sm border font-mono font-medium uppercase tracking-wider transition-colors",
        "disabled:cursor-not-allowed disabled:opacity-40",
        "focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-signal-info",
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    />
  )
);
Button.displayName = "Button";
