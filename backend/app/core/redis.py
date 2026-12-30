"""Redis client (optional). Redis is used for things that must be fast and expire by themselves:
  - rate limiting counters           (rl:*)
  - login failure counters / lock    (fail:*, lock:*)
  - refresh-token store (rotation)   (refresh:*)
  - revoked access tokens            (revoked:*)
  - cache of AI results by file hash (doccache:*)
"""
import redis.asyncio as aioredis

from .config import get_settings

_client = None


def get_redis():
    """Real Redis when REDIS_URL is set, otherwise the SQL-database fallback (no Redis / Docker needed)."""
    global _client
    if _client is None:
        url = get_settings().redis_url.strip()
        if url:
            _client = aioredis.from_url(url, decode_responses=True)
        else:
            from .kv import DbKV
            _client = DbKV()
    return _client


def set_redis(client) -> None:
    """Tests inject fakeredis here."""
    global _client
    _client = client
