interface LoadStatusProps {
  error: string | null;
  onRetry: () => void;
}

/** Shown while data is loading, or with a retry button if loading failed. */
export function LoadStatus({ error, onRetry }: LoadStatusProps) {
  if (error) {
    return (
      <div className="form-error load-error" role="alert">
        <span>{error}</span>
        <button className="button button--ghost" type="button" onClick={onRetry}>
          Try again
        </button>
      </div>
    );
  }
  return (
    <div className="load-status" role="status">
      <div className="spinner" aria-hidden="true" />
      <span>Loading…</span>
    </div>
  );
}
