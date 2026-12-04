import type { ReactNode } from 'react';

import { AppLayout } from '@/components/layout/AppLayout';
import { GuestRoute, ProtectedRoute } from '@/components/ProtectedRoute';
import { AuthProvider, useAuth } from '@/context/AuthContext';
import BlueprintPage from '@/pages/BlueprintPage';
import DashboardPage from '@/pages/DashboardPage';
import HistoryPage from '@/pages/HistoryPage';
import LandingPage from '@/pages/LandingPage';
import LoginPage from '@/pages/LoginPage';
import NewBlueprintPage from '@/pages/NewBlueprintPage';
import RegisterPage from '@/pages/RegisterPage';
import SettingsPage from '@/pages/SettingsPage';
import { Redirect, RouterProvider, useRouter } from '@/router/router';
import '@/styles/app.css';

const APP_PAGES: Record<string, ReactNode> = {
  '/dashboard': <DashboardPage />,
  '/new': <NewBlueprintPage />,
  '/history': <HistoryPage />,
  '/settings': <SettingsPage />,
};

function appPage(path: string): ReactNode {
  // Saved blueprints live under /history/ because /blueprints is an API path.
  const saved = /^\/history\/(\d+)$/.exec(path);
  if (saved) return <BlueprintPage key={saved[1]} id={Number(saved[1])} />;
  return APP_PAGES[path] ?? null;
}

function Routes() {
  const { path } = useRouter();
  const { user } = useAuth();

  if (path === '/') return <LandingPage />;
  if (path === '/login') return <GuestRoute><LoginPage /></GuestRoute>;
  if (path === '/register') return <GuestRoute><RegisterPage /></GuestRoute>;
  const page = appPage(path);
  if (page) {
    return (
      <ProtectedRoute>
        {/* The key clears page state if a different account takes over. */}
        <AppLayout key={user?.id}>{page}</AppLayout>
      </ProtectedRoute>
    );
  }
  return <Redirect to="/" />;
}

export default function App() {
  return (
    <RouterProvider>
      <AuthProvider>
        <Routes />
      </AuthProvider>
    </RouterProvider>
  );
}
