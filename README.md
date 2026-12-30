# سمجھ نامہ | Samajh Nama

Photograph a paper (bill, lab report, textbook page) and read it in **Urdu, Roman Urdu or English**, in the same layout,
with a summary, key words, voice and a "what should I do" card. Everything runs on **free services**.

```
backend/    FastAPI (MVC) + SQLAlchemy ORM + Redis + JWT auth + admin API + tests
frontend/   Next.js 14 (App Router, TypeScript), Lenis smooth scroll, no lazy loading, no Three.js
loadtests/  Grafana k6 scripts (smoke, user journey, brute-force protection)
COMPETITORS.md   competitor analysis and our extra features
```

## Run it (free stack)
```bash
# 1) Backend  (Python 3.11+)
pip install -r requirements-dev.txtcd backend && python -m venv .venv && source .venv/bin/activate

cp .env.example .env           # set SECRET_KEY, ADMIN_EMAIL/PASSWORD; add GEMINI_API_KEY (free: aistudio.google.com/apikey)
docker run -d -p 6379:6379 redis:7-alpine      # or a free Upstash Redis URL in REDIS_URL
uvicorn app.main:app --reload                  # docs: http://localhost:8000/docs

# 2) Frontend (Node 20+)
cd frontend && cp .env.example .env.local && npm install && npm run dev      # http://localhost:3000

# or everything at once (Postgres + Redis + API + web)
docker compose up --build
```
No `GEMINI_API_KEY` = **demo mode**: uploads return the bundled sample paper, so you can show the whole product offline.
First admin = `ADMIN_EMAIL` / `ADMIN_PASSWORD` from `.env`, created on startup.

Free hosting idea: frontend on Vercel, API on Render/Koyeb free, Postgres on Neon/Supabase free, Redis on Upstash free.

## MVC map (backend/app)
| Layer | Folder | Job |
|---|---|---|
| **Model** | `models/` | ORM tables: `User`, `Document`, `AuditLog` |
| **View** | `views/` | Pydantic schemas = the exact JSON shapes (input validation + output) |
| **Controller** | `controllers/` | All business rules: auth, quota, upload pipeline, admin actions |
| Routes | `routes/` | Thin HTTP layer that calls controllers |
| Services | `services/` | Outside world: Gemini, upload validation |
| Core | `core/` | config, DB, Redis, security, middleware, dependencies |

## Security layers (what and where)
- **Passwords**: Argon2id, run in a thread so logins never block the server (`core/security.py`). Strength rules, max length.
- **Login**: same error for unknown email and wrong password, equal timing; per-account lockout after 5 fails and per-IP rate limit (Redis).
- **Tokens**: 15-min JWT access token kept only in browser memory; 7-day opaque refresh token in an httpOnly cookie, stored hashed in Redis, **rotated on every use** (stolen old token fails). Logout revokes the access token too.
- **CSRF**: cookie routes need `X-Requested-With` header + strict CORS (exact origin, no `*`).
- **Authorization**: role from the DB on every request; admin router protected as a whole; documents checked by owner (IDOR safe, 404 not 403); admin cannot read paper content; admins cannot lock themselves out; disabling a user kills their sessions at once.
- **Uploads**: real magic-byte check, Pillow verify, decompression-bomb limit, re-encode (strips EXIF/GPS), size limit at middleware, photo never stored.
- **HTTP**: security headers, no-store cache, HSTS in production, API docs off in production, non-root Docker user, secrets only from env (app refuses weak `SECRET_KEY` in production).
- **Abuse/cost**: monthly quota per user, Redis cache of identical photos, rate limits per route.
- **Audit log**: logins and every admin action.

## Tests
```bash
cd backend && pytest -q            # 10 tests: auth, lockout, rotation, CSRF, IDOR, quota, uploads, admin
k6 run loadtests/smoke.js          # see loadtests/README.md
```
Measured here (2 CPU sandbox, SQLite + fake Redis): 50 virtual users, ~75 req/s, 0 % errors, p95 about 50 ms; brute force blocked after 5 tries.
Load testing found a real bug (Argon2 blocking the event loop); it is fixed.

## Notes / next steps
- Use **Alembic** migrations for production schema changes (the app uses `create_all` for simplicity).
- Real Urdu neural voice (Azure `ur-PK`) is not free; the app uses the browser's voices.
- Gemini free tier: Google may use submitted content to improve products. Move to the paid tier before real private papers.
- Add PDF upload and multi-page papers.


## Supabase (free Postgres) + migrations

1. Supabase > Project Settings > Database > copy the connection string, put it in `backend/.env` as `DATABASE_URL`
   (the `postgresql://` form is fine; TLS and the pooler on port 6543 are handled in `core/database.py`).
2. Create the tables (production never auto-creates them):

   ```bash
   cd backend
   alembic upgrade head
   ```
3. Change a model later? `alembic revision --autogenerate -m "what changed"` then `alembic upgrade head`.
4. Supabase RLS is not needed here: only this API talks to the database, never the browser.
   Keep the DB password secret (never put it in the frontend).
5. Redis is not in Supabase: use Upstash free and set `REDIS_URL` (`rediss://...`).

## Redis: what it does here (and why it is required)

Redis keeps short-lived, fast data that must not live in the SQL database:
login lockout counters, per-IP rate limits, refresh tokens (rotation) and revoked access tokens,
the AI result cache (same photo = no second AI call), the per-photo lock and the AI cooldown flag.
Free: Upstash (`REDIS_URL=rediss://default:PASSWORD@xxx.upstash.io:6379`) or `docker run -p 6379:6379 redis`.
This project has NO RAG: the AI reads one photo and answers directly, so there is no vector database.

## Keeping the free Gemini fast and unbreakable (`services/ai_gemini.py`)

- Shared HTTP connection pool, thinking switched off, photo shrunk to 1600 px -> faster answers.
- Max 3 parallel AI calls; the others wait in line instead of failing.
- 429/5xx/timeouts: retry with backoff (honours Retry-After).
- Main model busy -> automatic fallback to `GEMINI_FALLBACK_MODELS` (flash-lite has bigger free limits).
- A busy model rests for 30 s (circuit breaker), so the app answers fast with "try again" instead of hanging.
- Same photo twice (or double tap) -> one AI call only (Redis cache + lock).
- Off-schema answers are never saved.


## Lighthouse (mobile, simulated slow 4G + 4x CPU)

Last run on a 2-core sandbox: Home 88 / Login 96 performance; Accessibility, Best Practices and SEO 100 on all pages.
What mattered most: the torch effect measures every text cell once (not every frame), no full-screen blend-mode overlay,
self-hosted fonts via `next/font` (no render-blocking Google request), hero is a real `<img>` with high priority,
no opacity fade on the page root (it delayed LCP), accent colour darkened for contrast (4.5:1), favicon, no useless 401 on first visit.
Run it yourself: `npx lighthouse http://localhost:3000 --preset=desktop` (build with `npm run build && npm start`, not `npm run dev`).


## Deploy / run without Docker or Redis
See `DEPLOY.md` (Vercel + Supabase). `REDIS_URL` empty = the app keeps its short-lived data in the SQL database. Tests run both ways: `pytest` and `KV=db pytest`.
"# Paper-Explainer" 
