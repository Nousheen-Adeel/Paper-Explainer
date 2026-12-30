// Stress: keep adding users until 150 at once. We want to see p95 stay low and zero errors (or find the limit).
//   k6 run loadtests/stress.js
import http from 'k6/http';
import { check, sleep } from 'k6';
import { API, BASE, authH, register } from './lib.js';

export const options = {
  stages: [
    { duration: '20s', target: 50 }, { duration: '20s', target: 100 },
    { duration: '20s', target: 150 }, { duration: '10s', target: 0 },
  ],
  thresholds: { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<800'], checks: ['rate>0.99'] },
};

let user = null;

export default function () {
  if (!user) user = register('stress');
  check(http.get(`${BASE}/health`), { 'health 200': (r) => r.status === 200 });
  check(http.get(`${API}/samples/lab`), { 'sample 200': (r) => r.status === 200 });
  check(http.get(`${API}/documents`, authH(user.token)), { 'list 200': (r) => r.status === 200 });
  check(http.get(`${API}/auth/me`, authH(user.token)), { 'me 200': (r) => r.status === 200 });
  sleep(0.5);
}
