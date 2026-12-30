// Spike: a sudden crowd (e.g. someone shares the site in a WhatsApp group). 5 users -> 120 users in 5 s -> back.
// The API must stay up and recover.     k6 run loadtests/spike.js
import http from 'k6/http';
import { check, sleep } from 'k6';
import { API, BASE } from './lib.js';

export const options = {
  stages: [
    { duration: '10s', target: 5 }, { duration: '5s', target: 120 },
    { duration: '20s', target: 120 }, { duration: '5s', target: 5 }, { duration: '15s', target: 5 },
  ],
  thresholds: { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<1000'], checks: ['rate>0.99'] },
};

export default function () {
  check(http.get(`${BASE}/health`), { 'health 200': (r) => r.status === 200 });
  check(http.get(`${API}/samples/bill`), { 'sample 200': (r) => r.status === 200 });
  sleep(0.3);
}
