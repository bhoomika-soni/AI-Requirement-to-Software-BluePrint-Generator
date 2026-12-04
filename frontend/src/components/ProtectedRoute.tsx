import type { ReactNode } from 'react';

import { useAuth } from '@/context/AuthContext';
import { Redirect, useRouter } from '@/router/router';

const APP_PATHS = ['/dashboard', '/new', '/history', '/settings'];

/** Only ever redirect to a page inside this app. */
function safeNext(next: string | null): string {
  return next && (APP_PATHS.includes(next) || /^\/history\/\d+$/.test(next)) ? next : '/dashboard';
}

function SessionStatus() {
  const { status, retry } = useAuth();
  return (
    <main className="status-screen" role="status">
      {status === 'loading' ? (
        <>
          <div className="spinner" aria-hidden="true" />
          <p>Checking your session…</p>
        </>
      ) : (
        <>
          <p>Cannot reach the server. Check that the backend is running.</p>
          <button className="button button--primary" type="button" onClick={retry}>
            Try again
          </button>
        </>
      )}
    </main>
  );
}

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { status } = useAuth();
  const { path } = useRouter();
  if (status === 'loading' || status === 'unreachable') return <SessionStatus />;
  if (status === 'anonymous') return <Redirect to={`/login?next=${encodeURIComponent(path)}`} />;
  return <>{children}</>;
}

/** Login and registration pages: logged-in users are sent into the app. */
export function GuestRoute({ children }: { children: ReactNode }) {
  const { status } = useAuth();
  const { query } = useRouter();
  if (status === 'loading' || status === 'unreachable') return <SessionStatus />;
  if (status === 'authenticated') return <Redirect to={safeNext(query.get('next'))} />;
  return <>{children}</>;
}
