"""Entry point. Run:  uvicorn app.main:app --reload"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from . import models  # noqa: F401  (registers tables on Base.metadata)
from .controllers import audit  # noqa: F401
from .core.config import get_settings
from .core.database import Base, get_engine, session_factory
from .core.middleware import BodySizeLimitMiddleware, SecurityHeadersMiddleware
from .core.redis import get_redis
from .core.security import hash_password
from .models import User
from .routes import admin, auth, documents


async def bootstrap() -> None:
    """Dev: create tables automatically. Production: tables come from Alembic (`alembic upgrade head`).
    Both: create the first admin if it does not exist yet."""
    s = get_settings()
    if not s.is_prod:
        async with get_engine().begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    if not (s.admin_email and s.admin_password):
        return
    try:
        async with session_factory()() as db:
            exists = (await db.execute(select(User).where(User.email == s.admin_email.lower()))).scalar_one_or_none()
            if not exists:
                db.add(User(email=s.admin_email.lower(), name="Admin", role="admin",
                            password_hash=await hash_password(s.admin_password), monthly_quota=100000))
                await db.commit()
    except Exception:
        # In production the very first start can happen before `alembic upgrade head` ran.
        # Do not crash the whole API for that: the admin is created on the next start.
        if not s.is_prod:
            raise


@asynccontextmanager
async def lifespan(app: FastAPI):
    await bootstrap()
    yield


def create_app() -> FastAPI:
    s = get_settings()
    # No public API docs in production (smaller attack surface)
    app = FastAPI(title="Samajh Nama API", version="1.0", lifespan=lifespan,
                  docs_url=None if s.is_prod else "/docs", redoc_url=None, openapi_url=None if s.is_prod else "/openapi.json")

    # Middleware runs bottom-to-top for requests: CORS must be outermost so even error responses carry CORS headers.
    app.add_middleware(BodySizeLimitMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[s.frontend_origin],            # exact origin, never "*" with cookies
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Requested-With", "X-Client", "X-Gemini-Key"],
    )

    api = "/api/v1"
    app.include_router(auth.router, prefix=api)
    app.include_router(documents.router, prefix=api)
    app.include_router(admin.router, prefix=api)

    @app.get("/health")
    async def health():
        """Used by Docker/Render and k6 smoke tests. Checks Redis too."""
        try:
            await get_redis().ping()
            return {"status": "ok"}
        except Exception:
            return {"status": "degraded"}

    return app


app = create_app()
