import { useState } from 'react';
import type { FormEvent } from 'react';

import { AuthLayout } from '@/components/auth/AuthLayout';
import { FormField } from '@/components/auth/FormField';
import { useAuth } from '@/context/AuthContext';
import { Link, useRouter } from '@/router/router';
import { emailError, newPasswordError } from '@/utils/validation';

type Errors = Partial<Record<'name' | 'email' | 'password' | 'confirm', string>>;

export default function RegisterPage() {
  const { register } = useAuth();
  const { query } = useRouter();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    const found: Errors = {
      name: name.trim() ? undefined : 'Enter your name.',
      email: emailError(email),
      password: newPasswordError(password),
      confirm: confirm === password ? undefined : 'Passwords do not match.',
    };
    setErrors(found);
    setFormError(null);
    if (Object.values(found).some(Boolean)) return;

    setBusy(true);
    try {
      await register({ name: name.trim(), email: email.trim(), password });
    } catch (error) {
      setFormError(error instanceof Error ? error.message : 'Registration failed.');
      setBusy(false);
    }
  };

  const next = query.get('next');

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Keep every blueprint you generate in one place."
      footer={
        <>
          Already have an account?{' '}
          <Link to={next ? `/login?next=${encodeURIComponent(next)}` : '/login'}>Log in</Link>
        </>
      }
    >
      {formError ? <p className="form-error" role="alert">{formError}</p> : null}
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        <FormField label="Name" type="text" value={name} onChange={setName} autoComplete="name" error={errors.name} maxLength={100} />
        <FormField label="Email" type="email" value={email} onChange={setEmail} autoComplete="email" error={errors.email} maxLength={254} />
        <FormField label="Password" type="password" value={password} onChange={setPassword} autoComplete="new-password" error={errors.password} maxLength={128} />
        <FormField label="Confirm password" type="password" value={confirm} onChange={setConfirm} autoComplete="new-password" error={errors.confirm} maxLength={128} />
        <button className="button button--primary" type="submit" disabled={busy}>
          {busy ? 'Creating account…' : 'Create account'}
        </button>
      </form>
    </AuthLayout>
  );
}
