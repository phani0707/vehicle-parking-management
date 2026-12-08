import api, { AUTH_TOKEN_KEY } from './api';

export async function login(username, password) {
  const response = await api.post('/api/v1/auth/login', { username, password });
  const { access_token } = response.data;
  localStorage.setItem(AUTH_TOKEN_KEY, access_token);
  return response.data;
}

export async function getProfile() {
  const response = await api.get('/api/v1/auth/me');
  return response.data;
}

export async function registerAdmin(payload) {
  const response = await api.post('/api/v1/auth/register', payload);
  return response.data;
}

export function logout() {
  localStorage.removeItem(AUTH_TOKEN_KEY);
}
