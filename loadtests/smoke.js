// Quick sanity run (30 s): is the API alive and are the public routes fast?
//   k6 run loadtests/smoke.js
import http from 'k6/http';
import { check, sleep } from 'k6';
import { API, BASE } from './lib.js';

export const options = {
  vus: 3,
  duration: '30s',
  thresholds: {
    http_req_failed: ['rate<0.01'],      // under 1% errors
    http_req_duration: ['p(95)<300'],    // 95% of requests under 300 ms
  },
};

export default function () {
  check(http.get(`${BASE}/health`), { 'health ok': (r) => r.status === 200 });
  check(http.get(`${API}/samples/bill`), { 'sample ok': (r) => r.status === 200 });
  sleep(1);
}
