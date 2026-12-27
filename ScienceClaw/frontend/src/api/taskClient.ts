/**
 * Authenticated axios client for the task-service proxy.
 */
import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios';
import { clearStoredTokens, getStoredRefreshToken, getStoredToken, storeRefreshToken, storeToken } from './auth';

const TASK_SERVICE_BASE = (import.meta as any).env?.VITE_TASK_SERVICE_URL ?? '';

export const taskClient = axios.create({
  baseURL: TASK_SERVICE_BASE || '/task-service',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

taskClient.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshing: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = getStoredRefreshToken();
  if (!refreshToken) {
    clearStoredTokens();
    window.dispatchEvent(new CustomEvent('auth:logout'));
    return null;
  }
  if (!refreshing) {
    refreshing = axios
      .post('/api/v1/auth/refresh', { refresh_token: refreshToken })
      .then((response) => {
        const data = response.data?.data;
        if (!data?.access_token) {
          throw new Error('Invalid refresh response');
        }
        storeToken(data.access_token);
        if (data.refresh_token) {
          storeRefreshToken(data.refresh_token);
        }
        return data.access_token as string;
      })
      .catch(() => {
        clearStoredTokens();
        window.dispatchEvent(new CustomEvent('auth:logout'));
        return null;
      })
      .finally(() => {
        refreshing = null;
      });
  }
  return refreshing;
}

taskClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;
    if (error.response?.status === 401 && original && !original._retry) {
      original._retry = true;
      const token = await refreshAccessToken();
      if (token) {
        original.headers.Authorization = `Bearer ${token}`;
        return taskClient(original);
      }
    }
    return Promise.reject(error);
  }
);
