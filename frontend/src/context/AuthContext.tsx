import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';

import { ApiError, setAuthHandlers, setCsrfToken } from '@/services/apiClient';
import { fetchCurrentUser, loginUser, logoutUser, registerUser } from '@/services/authService';
import type { AuthResponse, LoginRequest, RegisterRequest, User } from '@/types/auth';

type AuthStatus = 'loading' | 'authenticated' | 'anonymous' | 'unreachable';

interface AuthValue {
  status: AuthStatus;
  user: User | null;
  sessionExpired: boolean;
  login: (body: LoginRequest) => Promise<void>;
  register: (body: RegisterRequest) => Promise<void>;
  logout: () => Promise<void>;
  retry: () => void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading');
  const [user, setUser] = useState<User | null>(null);
  const [sessionExpired, setSessionExpired] = useState(false);

  const signIn = useCallback((response: AuthResponse) => {
    setCsrfToken(response.csrf_token);
    setUser(response.user);
    setSessionExpired(false);
    setStatus('authenticated');
  }, []);

  const signOut = useCallback((expired: boolean) => {
    setCsrfToken(null);
    setUser(null);
    setSessionExpired(expired);
    setStatus('anonymous');
  }, []);

  // Runs on page load, so a refresh keeps the user logged in.
  const check = useCallback(async () => {
    setStatus('loading');
    try {
      signIn(await fetchCurrentUser());
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) signOut(false);
      else setStatus('unreachable');
    }
  }, [signIn, signOut]);

  useEffect(() => {
    void check();
  }, [check]);

  // While logged in, notice expiry or an account switch made in another tab.
  useEffect(() => {
    if (status !== 'authenticated') return undefined;

    const refresh = async () => {
      try {
        signIn(await fetchCurrentUser());
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) signOut(true);
      }
    };
    const onFocus = () => void refresh();

    setAuthHandlers({ onUnauthorized: () => signOut(true), onStaleCsrf: onFocus });
    window.addEventListener('focus', onFocus);
    return () => {
      setAuthHandlers(null);
      window.removeEventListener('focus', onFocus);
    };
  }, [status, signIn, signOut]);

  const login = useCallback(async (body: LoginRequest) => signIn(await loginUser(body)), [signIn]);

  const register = useCallback(
    async (body: RegisterRequest) => signIn(await registerUser(body)),
    [signIn],
  );

  const logout = useCallback(async () => {
    await logoutUser();
    signOut(false);
  }, [signOut]);

  const value = useMemo(
    () => ({ status, user, sessionExpired, login, register, logout, retry: () => void check() }),
    [status, user, sessionExpired, login, register, logout, check],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used inside AuthProvider');
  return value;
}
