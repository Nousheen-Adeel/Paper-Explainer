import io
import os

import fakeredis
import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image

# set BEFORE the app is imported
os.environ.update(DATABASE_URL="sqlite+aiosqlite:///./test.db", ADMIN_EMAIL="admin@test.dev",
                  ADMIN_PASSWORD="AdminPass12345", GEMINI_API_KEY="", FREE_MONTHLY_QUOTA="2", APP_ENV="development")


@pytest.fixture
async def client():
    from app.core import database, redis as rds
    if os.path.exists("test.db"):
        os.remove("test.db")
    # KV=db runs the whole suite on the Redis-free fallback (SQL database) instead of fakeredis
    rds.set_redis(None if os.environ.get("KV") == "db" else fakeredis.aioredis.FakeRedis(decode_responses=True))
    database.init_engine("sqlite+aiosqlite:///./test.db")
    from app.main import app, bootstrap
    await bootstrap()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        yield c
    await database.get_engine().dispose()


def png_bytes() -> bytes:
    b = io.BytesIO()
    Image.new("RGB", (40, 40), "white").save(b, "PNG")
    return b.getvalue()
