# Load tests (Grafana k6)

Install k6: https://grafana.com/docs/k6/latest/set-up/install-k6/

```
# start the API in DEMO mode (leave GEMINI_API_KEY empty so tests don't use your free AI quota)
cd backend && uvicorn app.main:app

k6 run loadtests/smoke.js              # 30 s sanity check
k6 run loadtests/user_journey.js       # 50 users register + browse + upload
k6 run loadtests/security_limits.js    # brute-force protection really blocks
BASE_URL=https://your-api.example k6 run loadtests/smoke.js
```
Thresholds fail the run (exit code 99) if error rate or p95 latency is too high, so it can run in CI.
Grafana dashboards: `k6 run --out experimental-prometheus-rw ...` (or Grafana Cloud k6 free tier).
Note: the register route is limited to 5/hour per IP in the API, so `user_journey.js` sees many 429s from one machine.
For a pure throughput test set the env var `RATE_LIMIT_OFF=1` on the API (dev only).


## All 6 tests in one command (each against a fresh API, no Redis/Postgres needed)

```
K6=/path/to/k6 bash loadtests/run_all.sh
```
| # | Script | What it proves |
|---|--------|----------------|
| 1 | smoke.js | API alive, public routes p95 < 300 ms |
| 2 | user_journey.js | 50 users: register + browse + upload, errors < 2% |
| 3 | admin_flow.js | admin panel works; normal user gets 403, no token 401 (100% of checks) |
| 4 | stress.js | ramps to 150 users, p95 < 800 ms, errors < 1% |
| 5 | spike.js | sudden 5 -> 120 users, API stays up, p95 < 1 s |
| 6 | security_limits.js | brute force is blocked (401 then 429, never 200) |
`serve_for_tests.py limits_off|limits_on` starts the API with in-memory Redis (limits_off = raw speed, limits_on = real rate limits).
