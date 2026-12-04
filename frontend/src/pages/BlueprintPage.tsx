import { BlueprintResult } from '@/components/blueprint/BlueprintResult';
import { LoadStatus } from '@/components/LoadStatus';
import { useLoad } from '@/hooks/useLoad';
import { Link } from '@/router/router';
import { fetchBlueprint } from '@/services/historyService';
import { formatDate } from '@/utils/dates';

/** A saved blueprint, read from the database without regenerating it. */
export default function BlueprintPage({ id }: { id: number }) {
  const { data, error, loading, reload } = useLoad(() => fetchBlueprint(id), String(id));

  return (
    <>
      <p className="back-link"><Link to="/history">← Back to history</Link></p>
      {loading || !data ? (
        <LoadStatus error={error} onRetry={reload} />
      ) : (
        <>
          <header className="page-header">
            <p className="eyebrow">Saved blueprint</p>
            <h1>{data.project_name}</h1>
            <p>Created {formatDate(data.created_at)}</p>
          </header>
          <BlueprintResult blueprint={data.generated_content} requirement={data.original_requirement} />
        </>
      )}
    </>
  );
}
