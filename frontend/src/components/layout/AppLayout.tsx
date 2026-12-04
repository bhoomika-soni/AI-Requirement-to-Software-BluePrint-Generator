import type { ReactNode } from 'react';

import { Brand } from '@/components/Brand';
import { useAuth } from '@/context/AuthContext';
import { useLogout } from '@/hooks/useLogout';
import { Link, useRouter } from '@/router/router';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: '▦' },
  { to: '/new', label: 'New Blueprint', icon: '＋' },
  { to: '/history', label: 'History', icon: '↺' },
  { to: '/settings', label: 'Settings', icon: '⚙' },
];

export function AppLayout({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const { path } = useRouter();
  const { handleLogout, busy, error } = useLogout();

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
              aria-current={path === item.to || path.startsWith(`${item.to}/`) ? 'page' : undefined}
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
