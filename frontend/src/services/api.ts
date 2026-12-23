import { useAuthStore } from '@/store/authStore';
import type { ApiEnvelope } from '@/types';

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') || '/api';

export class ApiError extends Error {
  status: number;
  code: string;
  constructor(message: string, status: number, code = 'API_ERROR') {
    super(message);
    this.status = status;
    this.code = code;
  }
}

let refreshPromise: Promise<string | null> | null = null;

async function attemptTokenRefresh(): Promise<string | null> {
  const { refreshToken, setSession, clearSession } = useAuthStore.getState();
  if (!refreshToken) return null;
  if (!refreshPromise) {
    refreshPromise = fetch(`${API_BASE}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken }),
    })
      .then(async (res) => {
        if (!res.ok) {
          clearSession();
          return null;
        }
        const json = (await res.json()) as ApiEnvelope<{
          access_token: string;
          refresh_token: string;
          user: ReturnType<typeof useAuthStore.getState>['user'];
        }>;
        if (json?.data?.access_token && json.data.user) {
          setSession(json.data.access_token, json.data.refresh_token, json.data.user);
          return json.data.access_token;
        }
        clearSession();
        return null;
      })
      .catch(() => {
        clearSession();
        return null;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

interface RequestOptions extends RequestInit {
  skipAuth?: boolean;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { skipAuth, headers, body, ...rest } = options;
  const isFormData = body instanceof FormData;
  const buildHeaders = (token: string | null): HeadersInit => ({
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...(headers || {}),
    ...(token && !skipAuth ? { Authorization: `Bearer ${token}` } : {}),
  });

  const currentToken = useAuthStore.getState().accessToken;
  let response = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers: buildHeaders(currentToken),
    body,
  });

  if (response.status === 401 && !skipAuth && path !== '/auth/login' && path !== '/auth/refresh') {
    const newToken = await attemptTokenRefresh();
    if (newToken) {
      response = await fetch(`${API_BASE}${path}`, {
        ...rest,
        headers: buildHeaders(newToken),
        body,
      });
    }
  }

  let json: ApiEnvelope<T> | null = null;
  try {
    json = (await response.json()) as ApiEnvelope<T>;
  } catch {
    json = null;
  }

  if (!response.ok || (json && json.success === false)) {
    const message = json?.error?.message || json?.message || `Request failed (${response.status})`;
    const code = json?.error?.code || 'REQUEST_FAILED';
    throw new ApiError(message, response.status, code);
  }

  return (json?.data as T) ?? ({} as T);
}

export const api = {
  get: <T>(path: string) => apiRequest<T>(path, { method: 'GET' }),
  post: <T>(path: string, data?: unknown) =>
    apiRequest<T>(path, {
      method: 'POST',
      body: data instanceof FormData ? data : JSON.stringify(data ?? {}),
    }),
  patch: <T>(path: string, data?: unknown) =>
    apiRequest<T>(path, { method: 'PATCH', body: JSON.stringify(data ?? {}) }),
  delete: <T>(path: string) => apiRequest<T>(path, { method: 'DELETE' }),
};
