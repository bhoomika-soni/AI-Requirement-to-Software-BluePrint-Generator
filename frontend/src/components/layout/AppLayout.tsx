import { useState } from 'react';
import type { ReactNode } from 'react';

import { Brand } from '@/components/Brand';
import { useAuth } from '@/context/AuthContext';
import { Link, useRouter } from '@/router/router';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: '▦' },
  { to: '/new', label: 'New Blueprint', icon: '＋' },
  { to: '/history', label: 'History', icon: '↺' },
  { to: '/settings', label: 'Settings', icon: '⚙' },
];

export function AppLayout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const { path, navigate } = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLogout = async () => {
    setBusy(true);
    setError(null);
    try {
      await logout();
      navigate('/login', { replace: true });
    } catch (caught) {
      // Stay logged in on screen if the server did not confirm the logout.
      setError(caught instanceof Error ? caught.message : 'Logout failed.');
      setBusy(false);
    }
  };

  return (
    <div className="layout">
      <aside className="sidebar">
        <Brand to="/dashboard" />
        <nav className="sidebar__nav" aria-label="Main">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              className="sidebar__link"
              aria-current={path === item.to ? 'page' : undefined}
            >
              <span aria-hidden="true">{item.icon}</span>
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="sidebar__account">
          <div className="sidebar__user">
            <strong>{user?.name}</strong>
            <span>{user?.email}</span>
          </div>
          <button className="button button--ghost" type="button" onClick={handleLogout} disabled={busy}>
            {busy ? 'Logging out…' : 'Logout'}
          </button>
          {error ? <p className="form-error" role="alert">{error}</p> : null}
        </div>
      </aside>
      <main className="layout__content">{children}</main>
    </div>
  );
}
