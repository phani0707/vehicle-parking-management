/**
 * Central Axios HTTP client with JWT authentication and failure telemetry.
 */

import axios from 'axios';
import { recordApiFailure } from '../observability/tracing';
import { API_BASE_URL } from '../utils/constants';

export const AUTH_TOKEN_KEY = 'parking_access_token';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem(AUTH_TOKEN_KEY);
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status || 0;
    const method = error.config?.method || 'GET';
    const urlPath = (error.config?.url || '').split('?')[0];

    recordApiFailure(method, urlPath, status);

    if (status === 401) {
      localStorage.removeItem(AUTH_TOKEN_KEY);
      window.dispatchEvent(new Event('auth:unauthorized'));
    }

    const message =
      error.response?.data?.message ||
      error.message ||
      'An unexpected network error occurred.';

    const normalizedError = new Error(message);
    normalizedError.status = status;
    normalizedError.errorCode = error.response?.data?.error_code || 'API_ERROR';
    normalizedError.details = error.response?.data?.details || {};
    return Promise.reject(normalizedError);
  }
);

export default api;
