import { useAuth } from '@/context/AuthContext';
import { Link } from '@/router/router';

export default function DashboardPage() {
  const { user } = useAuth();
  return (
    <>
      <header className="page-header">
        <p className="eyebrow">Dashboard</p>
        <h1>Welcome, {user?.name}</h1>
        <p>Project totals and recent activity arrive in Phase 5.</p>
      </header>
      <section className="panel placeholder">
        <h2>Start a blueprint</h2>
        <p>Describe an idea and AppForge AI will design it. The result is saved to your account.</p>
        <Link to="/new" className="button button--primary">Create new blueprint</Link>
      </section>
    </>
  );
}
