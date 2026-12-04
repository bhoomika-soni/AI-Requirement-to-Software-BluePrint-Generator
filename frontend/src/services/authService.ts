import { apiRequest } from './apiClient';
import type { AuthResponse, LoginRequest, RegisterRequest } from '@/types/auth';

export const fetchCurrentUser = () =>
  apiRequest<AuthResponse>('/auth/me', { skipAuthHandling: true });

export const loginUser = (body: LoginRequest) =>
  apiRequest<AuthResponse>('/auth/login', { method: 'POST', body, skipAuthHandling: true });

export const registerUser = (body: RegisterRequest) =>
  apiRequest<AuthResponse>('/auth/register', { method: 'POST', body, skipAuthHandling: true });

export const logoutUser = () => apiRequest<void>('/auth/logout', { method: 'POST' });
