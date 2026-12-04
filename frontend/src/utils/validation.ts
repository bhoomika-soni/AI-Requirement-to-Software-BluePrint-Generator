// These mirror the backend rules, which remain the real check.
const EMAIL_PATTERN = /^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$/;

export function emailError(value: string): string | undefined {
  return EMAIL_PATTERN.test(value.trim()) ? undefined : 'Enter a valid email address.';
}

export function newPasswordError(value: string): string | undefined {
  if (value.length < 8) return 'Use at least 8 characters.';
  if (!value.trim()) return 'Password cannot be only spaces.';
  return undefined;
}
