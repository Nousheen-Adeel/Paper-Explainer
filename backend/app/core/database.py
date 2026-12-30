"""Async SQLAlchemy engine + session factory. One session per request (see get_db)."""
import ssl
from pathlib import Path

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from .config import get_settings

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Base(DeclarativeBase):
    """All ORM models (the 'M' of MVC) inherit from this."""


_engine = None
_Session = None


def normalize_url(url: str) -> str:
    """Accept the URL exactly as Supabase/Neon show it (postgres://...) and make it work with asyncpg."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+asyncpg://" + url[len(prefix):]
    return url


def postgres_args(url: str) -> tuple[str, dict, dict]:
    """Return (clean_url, connect_args, engine_kwargs) for Postgres.

    - asyncpg does not understand ?sslmode=... (psycopg style) -> we strip it and pass ssl=True instead.
    - Supabase's *transaction pooler* (port 6543, pgbouncer) cannot use prepared statements, so we turn
      asyncpg's statement cache off and let the pooler (not SQLAlchemy) manage connections.
    """
    u = make_url(normalize_url(url))
    query = dict(u.query)
    sslmode = query.pop("sslmode", None)
    host = u.host or ""
    pgbouncer_flag = query.pop("pgbouncer", None)      # Supabase adds ?pgbouncer=true; asyncpg must not see it
    is_pooler = u.port == 6543 or "pooler.supabase" in host or pgbouncer_flag is not None
    connect_args: dict = {}
    if sslmode in ("require", "verify-ca", "verify-full") or "supabase" in host or "neon.tech" in host:
        # Hosted Postgres always needs TLS, with the certificate verified. Supabase signs with its own CA, so we
        # trust that CA file (plus the system ones) when it is present.
        ca = Path(get_settings().database_ca_cert)
        ca = ca if ca.is_absolute() else BACKEND_DIR / ca
        connect_args["ssl"] = ssl.create_default_context(cafile=str(ca)) if ca.is_file() else True
    if is_pooler:
        connect_args["statement_cache_size"] = 0         # pgbouncer transaction mode: no prepared statements
        connect_args["prepared_statement_name_func"] = lambda: ""
        kwargs = {"poolclass": NullPool}                 # the pooler already pools; don't pool twice
    else:
        kwargs = {"pool_pre_ping": True, "pool_size": 10, "max_overflow": 20}
    return u.set(query=query).render_as_string(hide_password=False), connect_args, kwargs


def init_engine(url: str | None = None):
    """Create the engine lazily so tests can point it at a throw-away database."""
    global _engine, _Session
    url = url or get_settings().database_url
    if url.startswith("sqlite"):
        # SQLite (dev only) allows ONE writer at a time: wait up to 30 s for the lock instead of failing.
        _engine = create_async_engine(url, connect_args={"timeout": 30})
        from sqlalchemy import event

        @event.listens_for(_engine.sync_engine, "connect")
        def _wal(dbapi_conn, _):
            dbapi_conn.execute("PRAGMA journal_mode=WAL")      # readers no longer block the writer
    else:
        clean_url, connect_args, kwargs = postgres_args(url)
        _engine = create_async_engine(clean_url, connect_args=connect_args, **kwargs)
    _Session = async_sessionmaker(_engine, expire_on_commit=False)
    return _engine


def get_engine():
    return _engine or init_engine()


async def get_db():
    """FastAPI dependency: yields a session and always closes it."""
    if _Session is None:
        init_engine()
    async with _Session() as session:  # type: ignore[misc]
        yield session


def session_factory():
    if _Session is None:
        init_engine()
    return _Session
