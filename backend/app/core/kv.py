"""Redis-free fallback. When REDIS_URL is empty the app stores its short-lived data (rate-limit counters,
login lock counters, refresh tokens, AI cache...) in the normal SQL database instead. It implements only the
handful of Redis commands the app uses, with the same names, so the rest of the code does not care which one it has.

Trade-off (be honest about it): a SQL table is slower than Redis and counters are not perfectly atomic under very
heavy parallel load. Fine for a demo, a small launch, or serverless hosting without Redis. For big traffic use Redis."""
import json
import random
import time

from sqlalchemy import delete, select

from ..models.kv import KVEntry
from .database import session_factory


def _now() -> float:
    return time.time()


class DbKV:
    async def _live(self, db, key: str) -> KVEntry | None:
        row = await db.get(KVEntry, key)
        if row and row.expires_at is not None and row.expires_at <= _now():
            await db.delete(row)          # expired: behave as if it never existed
            return None
        return row

    async def _gc(self, db) -> None:
        """Delete expired rows now and then (1 in 50 writes) so the table never grows forever."""
        if random.random() < 0.02:
            await db.execute(delete(KVEntry).where(KVEntry.expires_at.is_not(None), KVEntry.expires_at <= _now()))

    async def ping(self) -> bool:
        async with session_factory()() as db:
            await db.execute(select(KVEntry.key).limit(1))
        return True

    async def get(self, key: str):
        async with session_factory()() as db:
            row = await self._live(db, key)
            await db.commit()
            return row.value if row else None

    async def set(self, key: str, value, ex: int | None = None, nx: bool = False):
        async with session_factory()() as db:
            row = await self._live(db, key)
            if nx and row:
                await db.commit()
                return None
            exp = _now() + ex if ex else None
            if row:
                row.value, row.expires_at = str(value), exp
            else:
                db.add(KVEntry(key=key, value=str(value), expires_at=exp))
            await self._gc(db)
            await db.commit()
            return True

    async def delete(self, *keys: str) -> int:
        async with session_factory()() as db:
            n = 0
            for k in keys:
                row = await db.get(KVEntry, k)
                if row:
                    await db.delete(row); n += 1
            await db.commit()
            return n

    async def exists(self, *keys: str) -> int:
        async with session_factory()() as db:
            n = 0
            for k in keys:
                if await self._live(db, k):
                    n += 1
            await db.commit()
            return n

    async def incr(self, key: str) -> int:
        async with session_factory()() as db:
            row = await self._live(db, key)
            if row:
                row.value = str(int(row.value or 0) + 1); n = int(row.value)
            else:
                db.add(KVEntry(key=key, value="1", expires_at=None)); n = 1
            await db.commit()
            return n

    async def expire(self, key: str, seconds: int) -> bool:
        async with session_factory()() as db:
            row = await self._live(db, key)
            if row:
                row.expires_at = _now() + seconds
            await db.commit()
            return bool(row)

    async def ttl(self, key: str) -> int:
        async with session_factory()() as db:
            row = await self._live(db, key)
            await db.commit()
            if not row:
                return -2
            return -1 if row.expires_at is None else max(int(row.expires_at - _now()), 0)

    # ---- sets (used for "all refresh tokens of one user"): stored as a JSON list in one row ----
    async def _members(self, db, key: str) -> tuple[KVEntry | None, list]:
        row = await self._live(db, key)
        return row, (json.loads(row.value) if row and row.value else [])

    async def sadd(self, key: str, *members: str) -> int:
        async with session_factory()() as db:
            row, cur = await self._members(db, key)
            new = [m for m in members if m not in cur]
            cur += new
            if row:
                row.value = json.dumps(cur)
            else:
                db.add(KVEntry(key=key, value=json.dumps(cur), expires_at=None))
            await db.commit()
            return len(new)

    async def smembers(self, key: str) -> set:
        async with session_factory()() as db:
            _, cur = await self._members(db, key)
            await db.commit()
            return set(cur)

    async def srem(self, key: str, *members: str) -> int:
        async with session_factory()() as db:
            row, cur = await self._members(db, key)
            left = [m for m in cur if m not in members]
            if row:
                row.value = json.dumps(left)
            await db.commit()
            return len(cur) - len(left)
