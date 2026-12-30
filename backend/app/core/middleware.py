"""Cross-cutting protections applied to every response/request."""
from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .config import get_settings
from .redis import get_redis


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds browser-side protections. The API only returns JSON, so the CSP can be fully locked."""

    async def dispatch(self, request: Request, call_next):
        resp = await call_next(request)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        resp.headers["Cache-Control"] = "no-store"          # never let proxies cache personal data
        resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if get_settings().is_prod:
            resp.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
        return resp


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Rejects oversized bodies early (by Content-Length) before we read them into memory."""

    async def dispatch(self, request: Request, call_next):
        limit = (get_settings().max_upload_mb + 1) * 1024 * 1024    # +1 MB for multipart overhead
        cl = request.headers.get("content-length")
        if cl and cl.isdigit() and int(cl) > limit:
            return JSONResponse({"detail": "file_too_large"}, status_code=413)
        return await call_next(request)


def client_ip(request: Request) -> str:
    """Real client IP. X-Forwarded-For is spoofable, so we trust it ONLY when TRUST_PROXY is on."""
    if get_settings().trust_proxy:
        xff = request.headers.get("x-forwarded-for")
        if xff:
            return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(name: str, limit: int, window_s: int):
    """Dependency factory: fixed-window limiter in Redis, keyed by route name + client IP.
    Example: Depends(rate_limit("login", 10, 60)) -> max 10 login attempts per minute per IP."""

    async def dep(request: Request):
        s = get_settings()
        if s.rate_limit_off and not s.is_prod:
            return
        key = f"rl:{name}:{client_ip(request)}"
        r = get_redis()
        count = await r.incr(key)
        if count == 1:
            await r.expire(key, window_s)       # window starts at the first hit
        if count > limit:
            ttl = await r.ttl(key)
            raise HTTPException(429, detail="rate_limited", headers={"Retry-After": str(max(ttl, 1))})

    return dep
