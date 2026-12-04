import type { ReactNode } from 'react';

import { AppLayout } from '@/components/layout/AppLayout';
import { GuestRoute, ProtectedRoute } from '@/components/ProtectedRoute';
import { AuthProvider, useAuth } from '@/context/AuthContext';
import DashboardPage from '@/pages/DashboardPage';
import LandingPage from '@/pages/LandingPage';
import LoginPage from '@/pages/LoginPage';
import NewBlueprintPage from '@/pages/NewBlueprintPage';
import PlaceholderPage from '@/pages/PlaceholderPage';
import RegisterPage from '@/pages/RegisterPage';
import { Redirect, RouterProvider, useRouter } from '@/router/router';
import '@/styles/app.css';

const APP_PAGES: Record<string, ReactNode> = {
  '/dashboard': <DashboardPage />,
  '/new': <NewBlueprintPage />,
  '/history': (
    <PlaceholderPage
      key="history"
      title="History"
      text="Your blueprints are already being saved. Browsing and searching them comes next."
    />
  ),
  '/settings': (
    <PlaceholderPage key="settings" title="Settings" text="Profile and password settings come next." />
  ),
};

function Routes() {
  const { path } = useRouter();
  const { user } = useAuth();

  if (path === '/') return <LandingPage />;
  if (path === '/login') return <GuestRoute><LoginPage /></GuestRoute>;
  if (path === '/register') return <GuestRoute><RegisterPage /></GuestRoute>;
  if (path in APP_PAGES) {
    return (
      <ProtectedRoute>
        {/* The key clears page state if a different account takes over. */}
        <AppLayout key={user?.id}>{APP_PAGES[path]}</AppLayout>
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
