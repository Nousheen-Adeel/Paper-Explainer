"""Alembic environment (async). The database URL comes from the app settings (.env), never from alembic.ini,
so the same DATABASE_URL works for the app and for migrations (SQLite, Postgres, Supabase)."""
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from app import models  # noqa: F401  (registers every table on Base.metadata)
from app.core.config import get_settings
from app.core.database import Base, postgres_args

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
target_metadata = Base.metadata


def _engine():
    url = get_settings().database_url
    if url.startswith("sqlite"):
        return create_async_engine(url)
    clean_url, connect_args, kwargs = postgres_args(url)   # handles Supabase pooler + TLS
    kwargs.pop("pool_size", None); kwargs.pop("max_overflow", None)
    return create_async_engine(clean_url, connect_args=connect_args, **kwargs)


def _run(connection):
    # render_as_batch: SQLite cannot ALTER most things, batch mode makes the same migration work there too
    context.configure(connection=connection, target_metadata=target_metadata,
                      compare_type=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


async def run_async():
    engine = _engine()
    async with engine.connect() as conn:
        await conn.run_sync(_run)
    await engine.dispose()


def run_migrations_online():
    asyncio.run(run_async())


def run_migrations_offline():
    context.configure(url=get_settings().database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
