"""Starts the API for load tests with an in-memory Redis (no Redis install needed) and a throw-away SQLite file.
   python loadtests/serve_for_tests.py [limits_on|limits_off]
   limits_off = no rate limits (to measure raw speed). limits_on = real limits (for security tests)."""
import os, sys
mode = sys.argv[1] if len(sys.argv) > 1 else "limits_off"
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend")
sys.path.insert(0, root); os.chdir(root)
os.environ.update(FRONTEND_ORIGIN="http://localhost:3000", DATABASE_URL="sqlite+aiosqlite:////tmp/load.db",
                  ADMIN_EMAIL="admin@samajh.dev", ADMIN_PASSWORD="AdminPass12345", GEMINI_API_KEY="",
                  RATE_LIMIT_OFF="1" if mode == "limits_off" else "0", FREE_MONTHLY_QUOTA="1000000")
for f in ("/tmp/load.db", "/tmp/load.db-wal", "/tmp/load.db-shm"):
    if os.path.exists(f): os.remove(f)
import fakeredis
from app.core import redis as r
r.set_redis(fakeredis.aioredis.FakeRedis(decode_responses=True))
import uvicorn
uvicorn.run("app.main:app", host="127.0.0.1", port=8000, log_level="warning")
