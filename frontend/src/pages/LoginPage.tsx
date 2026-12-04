import { useState } from 'react';
import type { FormEvent } from 'react';

import { AuthLayout } from '@/components/auth/AuthLayout';
import { FormField } from '@/components/auth/FormField';
import { useAuth } from '@/context/AuthContext';
import { Link, useRouter } from '@/router/router';
import { emailError } from '@/utils/validation';

export default function LoginPage() {
  const { login, sessionExpired } = useAuth();
  const { query } = useRouter();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState<{ email?: string; password?: string }>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    const found = {
      email: emailError(email),
      password: password ? undefined : 'Enter your password.',
    };
    setErrors(found);
    setFormError(null);
    if (found.email || found.password) return;

    setBusy(true);
    try {
      // GuestRoute redirects once the user is logged in.
      await login({ email: email.trim(), password });
    } catch (error) {
      setFormError(error instanceof Error ? error.message : 'Login failed.');
      setBusy(false);
    }
  };

  const next = query.get('next');

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Log in to generate and save your blueprints."
      footer={
        <>
          New to AppForge AI?{' '}
          <Link to={next ? `/register?next=${encodeURIComponent(next)}` : '/register'}>Create an account</Link>
        </>
      }
    >
      {sessionExpired ? (
        <p className="notice" role="status">Your session ended. Please log in again.</p>
      ) : null}
      {formError ? <p className="form-error" role="alert">{formError}</p> : null}
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        <FormField label="Email" type="email" value={email} onChange={setEmail} autoComplete="email" error={errors.email} maxLength={254} />
        <FormField label="Password" type="password" value={password} onChange={setPassword} autoComplete="current-password" error={errors.password} maxLength={128} />
        <button className="button button--primary" type="submit" disabled={busy}>
          {busy ? 'Logging in…' : 'Log in'}
        </button>
      </form>
    </AuthLayout>
  );
}
