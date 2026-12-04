import { useState } from 'react';

import { Link } from '@/router/router';
import type { BlueprintSummary } from '@/types/history';
import { formatDate, summarise } from '@/utils/dates';

interface HistoryItemProps {
  blueprint: BlueprintSummary;
  /** Leave out to show the item without a delete button. */
  onDelete?: (blueprint: BlueprintSummary) => Promise<void>;
}

export function HistoryItem({ blueprint, onDelete }: HistoryItemProps) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDelete = async () => {
    if (!onDelete) return;
    setBusy(true);
    setError(null);
    try {
      await onDelete(blueprint);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Delete failed.');
      setBusy(false);
    }
  };

  return (
    <li className="panel history-item">
      <div className="history-item__body">
        <h3>{blueprint.project_name}</h3>
        <p>{summarise(blueprint.original_requirement)}</p>
        <small>
          {formatDate(blueprint.created_at)} · Score {Math.round(blueprint.consistency_score)}%
        </small>
        {error ? <p className="field__error" role="alert">{error}</p> : null}
      </div>
      <div className="history-item__actions">
        {confirming ? (
          <>
            <span>Delete this blueprint?</span>
            <button className="button button--danger" type="button" onClick={handleDelete} disabled={busy}>
              {busy ? 'Deleting…' : 'Yes, delete'}
            </button>
            <button className="button button--ghost" type="button" onClick={() => setConfirming(false)} disabled={busy}>
              Cancel
            </button>
          </>
        ) : (
          <>
            <Link
              to={`/history/${blueprint.id}`}
              className="button button--primary"
              aria-label={`View ${blueprint.project_name}`}
            >
              View
            </Link>
            {onDelete ? (
              <button
                className="button button--ghost"
                type="button"
                onClick={() => setConfirming(true)}
                aria-label={`Delete ${blueprint.project_name}`}
              >
                Delete
              </button>
            ) : null}
          </>
        )}
      </div>
    </li>
  );
}
