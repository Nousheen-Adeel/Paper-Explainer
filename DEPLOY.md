# Deploy on Vercel (backend + frontend), free, no Docker, Redis optional

You make **2 Vercel projects from the same GitHub repo** and one free Supabase database.

```
Browser --> frontend (Next.js, Vercel) --/api/v1/*--> backend (FastAPI, Vercel) --> Supabase (Postgres)
                                                                              \--> Upstash Redis (optional)
```
The browser only talks to the frontend site. Next.js forwards `/api/v1/*` to the backend (see `frontend/next.config.mjs`),
so the login cookie is first-party (works on iPhone/Safari) and CORS is not a problem.

## 1. Database (Supabase)
1. supabase.com -> New project -> save the database password.
2. Project Settings -> Database -> Connection string. Use the **Transaction pooler** (port 6543) for Vercel.
3. On your computer (once, and again after every model change):
   ```bash
   cd backend
   pip install -r requirements.txt
   DATABASE_URL="postgresql://postgres.xxxx:PASSWORD@aws-0-xx.pooler.supabase.com:6543/postgres" alembic upgrade head
   ```
   Vercel does NOT run migrations for you.

## 2. Backend project
Vercel -> Add New Project -> pick the repo -> **Root Directory: `backend`** (Framework: FastAPI is detected by itself).
Environment variables:

| Name | Value |
|------|-------|
| APP_ENV | production |
| SECRET_KEY | 40+ random characters (`python -c "import secrets;print(secrets.token_urlsafe(48))"`) |
| DATABASE_URL | the Supabase pooler URL from step 1 |
| COOKIE_SECURE | true |
| TRUST_PROXY | true |
| FRONTEND_ORIGIN | https://YOUR-FRONTEND.vercel.app (fill after step 3, then redeploy) |
| GEMINI_API_KEY | your key from aistudio.google.com/apikey (empty = demo mode) |
| MAX_UPLOAD_MB | 4 (Vercel accepts ~4.5 MB per request; the website shrinks photos before upload anyway) |
| ADMIN_EMAIL / ADMIN_PASSWORD | first admin, created on first start |
| REDIS_URL | leave EMPTY to use the database instead, or an Upstash `rediss://...` URL (faster, recommended later) |

Open `https://YOUR-BACKEND.vercel.app/health` -> `{"status":"ok"}`.
Use the project's production domain (not a preview URL): preview URLs can be behind Vercel login.

## 3. Frontend project
Add New Project -> same repo -> **Root Directory: `frontend`**.
| Name | Value |
|------|-------|
| BACKEND_URL | https://YOUR-BACKEND.vercel.app |
| NEXT_PUBLIC_API_URL | /api/v1 (already in `frontend/.env.production`) |

Deploy, open the site, register, upload a photo. Done.

## Good to know
- No Redis = the database stores counters, tokens and the AI cache (see `backend/app/core/kv.py`). Fine for launch; add Upstash when traffic grows.
- Vercel's free **Hobby** plan is for personal, non-commercial use. A paid product needs the Pro plan (or another host).
- Free Gemini limits are small and shared by all users. See README "Keeping the free Gemini fast".
- Function time limit is set to 120 s in `backend/vercel.json`; a normal photo takes a few seconds.
- Run without Docker locally: `uvicorn app.main:app --reload` (SQLite, no Redis) and `npm run dev`.
