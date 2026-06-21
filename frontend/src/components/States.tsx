import { AlertCircle, Loader2 } from "lucide-react";

export function LoadingState({ label = "Loading" }: { label?: string }) {
  return (
    <div className="state">
      <Loader2 className="spin" size={18} aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="state state-error">
      <AlertCircle size={18} aria-hidden="true" />
      <span>{message}</span>
      {onRetry && <button type="button" className="button button-small" onClick={onRetry}>Retry</button>}
    </div>
  );
}

export function EmptyState({ label }: { label: string }) {
  return <div className="state state-empty">{label}</div>;
}
