import { useEffect, useState } from 'react';

import { HistoryItem } from '@/components/blueprint/HistoryItem';
import { LoadStatus } from '@/components/LoadStatus';
import { useLoad } from '@/hooks/useLoad';
import { Link, useRouter } from '@/router/router';
import { deleteBlueprint, fetchBlueprints } from '@/services/historyService';
import type { BlueprintSummary } from '@/types/history';

const PAGE_SIZE = 10;

export default function HistoryPage() {
  const { query } = useRouter();
  const [input, setInput] = useState(() => (query.get('search') ?? '').slice(0, 200));
  const [search, setSearch] = useState(() => input.trim());
  const [page, setPage] = useState(0);

  // Wait for a pause in typing before searching.
  useEffect(() => {
    const next = input.trim();
    if (next === search) return undefined;
    const timer = window.setTimeout(() => {
      setSearch(next);
      setPage(0);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [input, search]);

  const { data, error, loading, reload } = useLoad(
    () => fetchBlueprints({ search, limit: PAGE_SIZE, offset: page * PAGE_SIZE }),
    `${search}\n${page}`,
  );

  const handleDelete = async (blueprint: BlueprintSummary) => {
    await deleteBlueprint(blueprint);
    // If that was the only item on a later page, step back one page.
    if (data && data.items.length === 1 && page > 0) setPage(page - 1);
    else reload();
  };

  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <>
      <header className="page-header">
        <p className="eyebrow">History</p>
        <h1>Saved blueprints</h1>
      </header>

      <label className="search-box">
        <span className="sr-only">Search by project name</span>
        <input
          type="search"
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Search by project name"
          maxLength={200}
        />
      </label>

      {loading || !data ? (
        <LoadStatus error={error} onRetry={reload} />
      ) : data.items.length === 0 ? (
        <div className="empty-state">
          {search ? `No projects match “${search}”.` : <>No blueprints yet. <Link to="/new">Create one</Link>.</>}
        </div>
      ) : (
        <>
          <ul className="history-list">
            {data.items.map((blueprint) => (
              <HistoryItem key={blueprint.id} blueprint={blueprint} onDelete={handleDelete} />
            ))}
          </ul>
          <nav className="pagination" aria-label="History pages">
            <button className="button button--ghost" type="button" onClick={() => setPage(page - 1)} disabled={page === 0}>
              Previous
            </button>
            <span>Page {page + 1} of {pages} · {data.total} total</span>
            <button className="button button--ghost" type="button" onClick={() => setPage(page + 1)} disabled={page + 1 >= pages}>
              Next
            </button>
          </nav>
        </>
      )}
    </>
  );
}
