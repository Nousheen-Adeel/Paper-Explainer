#!/usr/bin/env bash
# Runs all 6 k6 tests, each against a fresh API. Usage:  K6=/path/to/k6 bash loadtests/run_all.sh
cd "$(dirname "$0")/.."
K6=${K6:-k6}
fail=0
run() {  # run <script> <limits_on|limits_off>
  python loadtests/serve_for_tests.py "$2" & pid=$!
  for i in $(seq 1 40); do curl -sf localhost:8000/health >/dev/null && break; sleep 0.5; done
  echo "=== $1 ($2)"; "$K6" run --quiet --no-usage-report "loadtests/$1" > "/tmp/k6_$1.txt" 2>&1; code=$?
  grep -E "✓|✗|checks_|http_req_duration\.\.\.|http_req_failed|http_reqs|iterations\.\.\." "/tmp/k6_$1.txt" | head -14
  [ $code -eq 0 ] && echo "RESULT $1: PASS" || { echo "RESULT $1: FAIL (exit $code)"; fail=1; }
  kill $pid 2>/dev/null; wait $pid 2>/dev/null
}
run smoke.js limits_off
run user_journey.js limits_off
run admin_flow.js limits_off
run stress.js limits_off
run spike.js limits_off
run security_limits.js limits_on
exit $fail
