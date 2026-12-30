// Realistic traffic: users register, look at their documents and upload a paper.
// Load shape: ramp up to 50 users, hold, ramp down.     k6 run loadtests/user_journey.js
// NOTE: uploads call Gemini when GEMINI_API_KEY is set. For load tests leave the key EMPTY (demo mode),
// otherwise you will burn the free-tier quota in seconds.
import http from 'k6/http';
import { check, group, sleep } from 'k6';
import encoding from 'k6/encoding';
import { API, authH, register } from './lib.js';

export const options = {
  stages: [
    { duration: '30s', target: 50 },
    { duration: '1m', target: 50 },
    { duration: '20s', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.02'],
    'http_req_duration{name:list}': ['p(95)<400'],
    'http_req_duration{name:upload}': ['p(95)<1500'],
  },
};

// tiny valid 1x1 PNG so the upload validator accepts it
const PNG = encoding.b64decode(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==');

export function setup() { return {}; }

let user = null;   // module-level = one account per virtual user, reused for every iteration (like a real person)

export default function () {
  if (!user) group('register', () => { user = register('journey'); });

  group('browse', () => {
    const r = http.get(`${API}/documents`, { ...authH(user.token), tags: { name: 'list' } });
    check(r, { 'list 200': (x) => x.status === 200 });
  });

  group('upload', () => {
    const r = http.post(`${API}/documents`,
      { file: http.file(PNG, 'paper.png', 'image/png'), hint: 'bill' },
      { ...authH(user.token), tags: { name: 'upload' },
        responseCallback: http.expectedStatuses(201, 429) });   // 429 is a correct answer here, don't count it as a failure
    // 201 = ok, 429 = quota/rate limit (expected under load, proves the protections work)
    check(r, { 'upload ok or limited': (x) => x.status === 201 || x.status === 429 });
  });
  sleep(1);
}
