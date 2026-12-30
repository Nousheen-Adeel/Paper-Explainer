// Admin panel under load + access control: admin sees everything, a normal user gets 403.
//   k6 run loadtests/admin_flow.js        (needs ADMIN_EMAIL / ADMIN_PASSWORD of the API, defaults below)
import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { API, JSON_H, authH, register } from './lib.js';

export const options = {
  vus: 10, duration: '30s',
  thresholds: { checks: ['rate==1'], http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<500'] },
};

export function setup() {
  const r = http.post(`${API}/auth/login`, JSON.stringify({
    email: __ENV.ADMIN_EMAIL || 'admin@samajh.dev', password: __ENV.ADMIN_PASSWORD || 'AdminPass12345' }), JSON_H);
  check(r, { 'admin login 200': (x) => x.status === 200 });
  return { token: r.json('access_token') };
}

let normal = null;   // one ordinary account per virtual user

export default function (data) {
  if (!normal) normal = register('adminflow');
  const admin = authH(data.token), user = authH(normal.token);

  group('admin can read', () => {
    for (const p of ['/admin/stats', '/admin/users', '/admin/documents', '/admin/audit']) {
      check(http.get(`${API}${p}`, admin), { [`admin ${p} 200`]: (x) => x.status === 200 });
    }
  });
  group('normal user is blocked', () => {
    // 403 is the CORRECT answer here, so tell k6 not to count it as a failed request
    const ex = { responseCallback: http.expectedStatuses(403) };
    for (const p of ['/admin/stats', '/admin/users', '/admin/audit']) {
      check(http.get(`${API}${p}`, { ...user, ...ex }), { [`user ${p} 403`]: (x) => x.status === 403 });
    }
    const anon = http.get(`${API}/admin/stats`, { responseCallback: http.expectedStatuses(401) });
    check(anon, { 'no token 401': (x) => x.status === 401 });
  });
  sleep(1);
}
