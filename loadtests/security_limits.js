// Proves the defences hold: brute-force login must get locked/limited, not served forever.
//   k6 run loadtests/security_limits.js
import http from 'k6/http';
import { check } from 'k6';
import { API, JSON_H } from './lib.js';

export const options = { vus: 1, iterations: 30, thresholds: { checks: ['rate>0.95'] } };

export default function () {
  const r = http.post(`${API}/auth/login`,
    JSON.stringify({ email: 'victim@load.example.com', password: 'wrong-guess-' + __ITER }), JSON_H);
  // first attempts: 401. After the limit/lockout: 429. Never 200.
  check(r, { 'never logs in': (x) => x.status === 401 || x.status === 429 });
  if (__ITER > 25) check(r, { 'blocked by now': (x) => x.status === 429 });
}
