import { useState } from 'react';
import type { FormEvent } from 'react';

import { FormField } from '@/components/auth/FormField';
import { useAuth } from '@/context/AuthContext';
import { useLogout } from '@/hooks/useLogout';
import { formatDate } from '@/utils/dates';
import { newPasswordError } from '@/utils/validation';

type Message = { kind: 'success' | 'error'; text: string } | null;

function FormMessage({ message }: { message: Message }) {
  if (!message) return null;
  return message.kind === 'success' ? (
    <p className="success-note" role="status">{message.text}</p>
  ) : (
    <p className="form-error" role="alert">{message.text}</p>
  );
}

const failure = (error: unknown): Message => ({
  kind: 'error',
  text: error instanceof Error ? error.message : 'Something went wrong.',
});

function ProfileForm() {
  const { user, updateName } = useAuth();
  const [name, setName] = useState(user?.name ?? '');
  const [nameError, setNameError] = useState<string>();
  const [message, setMessage] = useState<Message>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setMessage(null);
    if (!name.trim()) {
      setNameError('Enter your name.');
      return;
    }
    setNameError(undefined);
    setBusy(true);
    try {
      await updateName(name.trim());
      setName(name.trim());
      setMessage({ kind: 'success', text: 'Name updated.' });
    } catch (error) {
      setMessage(failure(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="panel settings-card">
      <h2>Profile</h2>
      <dl className="profile-list">
        <dt>Email</dt>
        <dd>{user?.email}</dd>
        <dt>Member since</dt>
        <dd>{user ? formatDate(user.created_at) : ''}</dd>
      </dl>
      <FormMessage message={message} />
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        <FormField label="Name" type="text" value={name} onChange={setName} autoComplete="name" error={nameError} maxLength={100} />
        <button className="button button--primary" type="submit" disabled={busy}>
          {busy ? 'Saving…' : 'Save name'}
        </button>
      </form>
    </section>
  );
}

type PasswordErrors = Partial<Record<'current' | 'next' | 'confirm', string>>;

function PasswordForm() {
  const { changePassword } = useAuth();
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [errors, setErrors] = useState<PasswordErrors>({});
  const [message, setMessage] = useState<Message>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    const found: PasswordErrors = {
      current: current ? undefined : 'Enter your current password.',
      next: newPasswordError(next) ?? (next === current ? 'Choose a different password.' : undefined),
      confirm: confirm === next ? undefined : 'Passwords do not match.',
    };
    setErrors(found);
    setMessage(null);
    if (Object.values(found).some(Boolean)) return;

    setBusy(true);
    try {
      await changePassword({ current_password: current, new_password: next });
      setCurrent('');
      setNext('');
      setConfirm('');
      setMessage({ kind: 'success', text: 'Password changed. Other devices have been logged out.' });
    } catch (error) {
      setMessage(failure(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="panel settings-card">
      <h2>Change password</h2>
      <FormMessage message={message} />
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        <FormField label="Current password" type="password" value={current} onChange={setCurrent} autoComplete="current-password" error={errors.current} maxLength={128} />
        <FormField label="New password" type="password" value={next} onChange={setNext} autoComplete="new-password" error={errors.next} maxLength={128} />
        <FormField label="Confirm new password" type="password" value={confirm} onChange={setConfirm} autoComplete="new-password" error={errors.confirm} maxLength={128} />
        <button className="button button--primary" type="submit" disabled={busy}>
          {busy ? 'Changing…' : 'Change password'}
        </button>
      </form>
    </section>
  );
}

export default function SettingsPage() {
  const { handleLogout, busy, error } = useLogout();

  return (
    <>
      <header className="page-header">
        <p className="eyebrow">Settings</p>
        <h1>Your account</h1>
      </header>
      <div className="settings-grid">
        <ProfileForm />
        <PasswordForm />
        <section className="panel settings-card">
          <h2>Log out</h2>
          <p>End your session on this device.</p>
          {error ? <p className="form-error" role="alert">{error}</p> : null}
          <button className="button button--ghost" type="button" onClick={handleLogout} disabled={busy}>
            {busy ? 'Logging out…' : 'Log out of AppForge AI'}
          </button>
        </section>
      </div>
    </>
  );
}
