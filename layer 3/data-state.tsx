import { AlertTriangle, Loader2, Inbox } from "lucide-react";

export function LoadingState({ label = "Fetching from backend…" }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-12 text-muted">
      <Loader2 className="h-4 w-4 animate-spin text-signal-info" />
      <p className="font-mono text-[11px] uppercase tracking-wider">{label}</p>
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-12 text-center">
      <AlertTriangle className="h-4 w-4 text-signal-crit" />
      <p className="font-mono text-[11px] uppercase tracking-wider text-signal-crit">
        Backend request failed
      </p>
      <p className="max-w-sm text-[11px] text-muted">{error.message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="mt-1 font-mono text-[10px] uppercase tracking-wider text-signal-info hover:underline"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ label }: { label: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-12 text-muted">
      <Inbox className="h-4 w-4" />
      <p className="font-mono text-[11px] uppercase tracking-wider">{label}</p>
    </div>
  );
}
