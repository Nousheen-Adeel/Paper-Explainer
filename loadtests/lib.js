// Shared helpers for all k6 scripts.
import http from 'k6/http';
import { check } from 'k6';

export const BASE = __ENV.BASE_URL || 'http://localhost:8000';
export const API = `${BASE}/api/v1`;
export const JSON_H = { headers: { 'Content-Type': 'application/json' } };

// Each virtual user (VU) gets its own account, so we test real parallel users, not one user 100 times.
export function register(prefix) {
  const email = `${prefix}-${__VU}-${Date.now()}-${Math.floor(Math.random() * 1e6)}@load.example.com`;
  const r = http.post(`${API}/auth/register`,
    JSON.stringify({ email, name: 'Load User', password: 'LoadTest-Pass-123' }), JSON_H);
  check(r, { 'register 201': (x) => x.status === 201 });
  return { email, token: r.json('access_token') };
}

export const authH = (token) => ({ headers: { Authorization: `Bearer ${token}` } });
