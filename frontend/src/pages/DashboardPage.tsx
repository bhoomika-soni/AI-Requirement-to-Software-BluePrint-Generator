import { HistoryItem } from '@/components/blueprint/HistoryItem';
import { LoadStatus } from '@/components/LoadStatus';
import { useAuth } from '@/context/AuthContext';
import { useLoad } from '@/hooks/useLoad';
import { Link } from '@/router/router';
import { fetchBlueprints, fetchProjects } from '@/services/historyService';
import { formatDate, summarise } from '@/utils/dates';

const loadDashboard = async () => {
  const [projects, blueprints] = await Promise.all([
    fetchProjects({ limit: 5 }),
    fetchBlueprints({ limit: 5 }),
  ]);
  return { projects, blueprints };
};

export default function DashboardPage() {
  const { user } = useAuth();
  const { data, error, loading, reload } = useLoad(loadDashboard, 'dashboard');

  return (
    <>
      <header className="page-header page-header--split">
        <div>
          <p className="eyebrow">Dashboard</p>
          <h1>Welcome, {user?.name}</h1>
        </div>
        <Link to="/new" className="button button--primary">Create New Blueprint</Link>
      </header>

      {loading || !data ? (
        <LoadStatus error={error} onRetry={reload} />
      ) : (
        <>
          <div className="stat-grid">
            <article className="panel stat">
              <span>Total projects</span>
              <strong>{data.projects.total}</strong>
            </article>
            <article className="panel stat">
              <span>Total blueprints</span>
              <strong>{data.blueprints.total}</strong>
            </article>
          </div>

          <section className="dashboard-section">
            <h2>Recent projects</h2>
            {data.projects.items.length === 0 ? (
              <div className="empty-state">No projects yet.</div>
            ) : (
              <ul className="project-grid">
                {data.projects.items.map((project) => (
                  <li className="panel project-card" key={project.id}>
                    <h3>
                      <Link to={`/history?search=${encodeURIComponent(project.project_name)}`}>
                        {project.project_name}
                      </Link>
                    </h3>
                    <p>{summarise(project.original_requirement, 100)}</p>
                    <small>
                      {project.blueprint_count} blueprint{project.blueprint_count === 1 ? '' : 's'} · Updated{' '}
                      {formatDate(project.updated_at)}
                    </small>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="dashboard-section">
            <h2>Recent blueprint history</h2>
            {data.blueprints.items.length === 0 ? (
              <div className="empty-state">Your generated blueprints will appear here.</div>
            ) : (
              <ul className="history-list">
                {data.blueprints.items.map((blueprint) => (
                  <HistoryItem key={blueprint.id} blueprint={blueprint} />
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </>
  );
}
