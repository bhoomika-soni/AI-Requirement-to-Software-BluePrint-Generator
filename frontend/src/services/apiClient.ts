export const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '');

export class ApiError extends Error {
  readonly status: number;
  readonly details: unknown;

  constructor(message: string, status: number, details?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.details = details;
  }
}

interface AuthHandlers {
  onUnauthorized: () => void;
  onStaleCsrf: () => void;
}

// Kept in memory only. The login token itself is an HTTP-only cookie that
// JavaScript cannot read.
let csrfToken: string | null = null;
let handlers: AuthHandlers | null = null;

export function setCsrfToken(token: string | null): void {
  csrfToken = token;
}

export function setAuthHandlers(next: AuthHandlers | null): void {
  handlers = next;
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE';
  body?: unknown;
  timeoutMs?: number;
  /** Set for calls where a 401 does not mean the session expired. */
  skipAuthHandling?: boolean;
  /** Called with the successful response, for reading headers. */
  onResponse?: (response: Response) => void;
}

function readMessage(details: unknown, status: number): string {
  const detail = (details as { detail?: unknown } | null)?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => String(item?.msg ?? '').replace(/^Value error, /, '')).join(' ');
  }
  if (status >= 500) return `Server error (${status}). Check that the backend is running.`;
  return `Request failed with status ${status}.`;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, timeoutMs = 20000, skipAuthHandling = false, onResponse } = options;
  const headers: Record<string, string> = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (method !== 'GET' && csrfToken) headers['X-CSRF-Token'] = csrfToken;

  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    let response: Response;
    try {
      response = await fetch(`${API_BASE}${path}`, {
        method,
        headers,
        body: body === undefined ? undefined : JSON.stringify(body),
        credentials: 'include',
        signal: controller.signal,
      });
    } catch {
      throw new ApiError(
        controller.signal.aborted
          ? 'The server took too long to respond.'
          : 'Cannot reach the server. Check that the backend is running.',
        0,
      );
    }

    const text = await response.text();
    let data: unknown = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        data = text;
      }
    }

    if (!response.ok) {
      const message = readMessage(data, response.status);
      if (!skipAuthHandling) {
        if (response.status === 401) handlers?.onUnauthorized();
        if (response.status === 403 && message.includes('CSRF')) handlers?.onStaleCsrf();
      }
      throw new ApiError(message, response.status, data);
    }

    onResponse?.(response);
    return data as T;
  } finally {
    window.clearTimeout(timeoutId);
  }
}
