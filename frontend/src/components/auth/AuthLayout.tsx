import type { ReactNode } from 'react';

import { Brand } from '@/components/Brand';

interface AuthLayoutProps {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
}

export function AuthLayout({ title, subtitle, children, footer }: AuthLayoutProps) {
  return (
    <main className="auth-page">
      <Brand />
      <section className="panel auth-card">
        <h1>{title}</h1>
        <p className="auth-card__subtitle">{subtitle}</p>
        {children}
        <p className="auth-card__footer">{footer}</p>
      </section>
    </main>
  );
}
