import type { AssetStatus, Severity } from "./types";

export const severityColor: Record<Severity, string> = {
  low: "text-signal-safe border-signal-safe/40 bg-signal-safe/10",
  medium: "text-signal-info border-signal-info/40 bg-signal-info/10",
  high: "text-signal-warn border-signal-warn/40 bg-signal-warn/10",
  critical: "text-signal-crit border-signal-crit/40 bg-signal-crit/10",
};

export const severityDot: Record<Severity, string> = {
  low: "bg-signal-safe",
  medium: "bg-signal-info",
  high: "bg-signal-warn",
  critical: "bg-signal-crit",
};

export const statusColor: Record<AssetStatus, string> = {
  healthy: "text-signal-safe border-signal-safe/40 bg-signal-safe/10",
  watch: "text-signal-warn border-signal-warn/40 bg-signal-warn/10",
  compromised: "text-signal-crit border-signal-crit/40 bg-signal-crit/10",
  contained: "text-signal-info border-signal-info/40 bg-signal-info/10",
  recovering: "text-signal-safe border-signal-safe/40 bg-signal-safe/10",
};

export const statusLabel: Record<AssetStatus, string> = {
  healthy: "Healthy",
  watch: "Watch",
  compromised: "Compromised",
  contained: "Contained",
  recovering: "Recovering",
};
