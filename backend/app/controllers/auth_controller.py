"""Auth business logic (the 'C' of MVC). Routes call these functions; these functions know the rules."""
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.config import get_settings
from ..core.redis import get_redis
from ..core.security import (create_access_token, hash_password, new_refresh_token, password_problems,
                             sha256, verify_password)
from ..models import User
from . import audit


async def register(db: AsyncSession, email: str, name: str, password: str, ip: str) -> User:
    problems = password_problems(password)
    if problems:
        raise HTTPException(422, detail={"code": "weak_password", "problems": problems})
    email = email.lower()
    if (await db.execute(select(User).where(User.email == email))).scalar_one_or_none():
        # Same message style as login: we do say it's taken (needed for UX), but registration is rate limited.
        raise HTTPException(409, "email_taken")
    user = User(email=email, name=name.strip(), password_hash=await hash_password(password),
                monthly_quota=get_settings().free_monthly_quota)
    db.add(user)
    await db.commit()
    await audit.log(db, "user.register", user.id, email, ip)
    return user


async def login(db: AsyncSession, email: str, password: str, ip: str) -> User:
    """Brute-force defence: after N failures the ACCOUNT is locked for a while (per email, so botnets
    using many IPs still get stopped). The per-IP rate limit on the route covers the other direction."""
    s, r = get_settings(), get_redis()
    email = email.lower()
    if await r.exists(f"lock:{email}"):
        raise HTTPException(429, "account_locked")

    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    # verify_password runs even for unknown emails (dummy hash) -> equal timing, no user enumeration
    ok = await verify_password(password, user.password_hash if user else None)
    if not ok or not user:
        fails = await r.incr(f"fail:{email}")
        await r.expire(f"fail:{email}", s.login_lock_min * 60)
        if fails >= s.login_max_fails:
            await r.set(f"lock:{email}", 1, ex=s.login_lock_min * 60)
        await audit.log(db, "login.fail", user.id if user else None, email, ip)
        raise HTTPException(401, "invalid_credentials")        # identical message for both cases
    if not user.is_active:
        raise HTTPException(403, "account_disabled")

    await r.delete(f"fail:{email}")
    user.last_login_at = datetime.now(timezone.utc)
    await db.commit()
    await audit.log(db, "login.ok", user.id, email, ip)
    return user


async def issue_tokens(user: User) -> tuple[str, int, str]:
    """Access token (short, returned in JSON, kept in memory by the browser) +
    refresh token (long, httpOnly cookie, stored hashed in Redis so we can revoke it)."""
    s, r = get_settings(), get_redis()
    access, _jti, _exp = create_access_token(user.id, user.role)
    refresh = new_refresh_token()
    h = sha256(refresh)
    await r.set(f"refresh:{h}", user.id, ex=s.refresh_ttl_days * 86400)
    await r.sadd(f"sessions:{user.id}", h)                      # index, so we can revoke ALL sessions of a user
    await r.expire(f"sessions:{user.id}", s.refresh_ttl_days * 86400)
    return access, s.access_ttl_min * 60, refresh


async def rotate_refresh(db: AsyncSession, refresh: str | None) -> tuple[User, str, int, str]:
    """Refresh-token ROTATION: each refresh token works once. If a stolen old token is replayed,
    it is already gone from Redis and the request fails."""
    if not refresh:
        raise HTTPException(401, "no_refresh_token")
    r = get_redis()
    h = sha256(refresh)
    uid = await r.get(f"refresh:{h}")
    if not uid:
        raise HTTPException(401, "invalid_refresh_token")
    await r.delete(f"refresh:{h}")
    await r.srem(f"sessions:{uid}", h)
    user = await db.get(User, int(uid))
    if not user or not user.is_active:
        raise HTTPException(401, "account_disabled")
    access, ttl, new_refresh = await issue_tokens(user)
    return user, access, ttl, new_refresh


async def logout(refresh: str | None, access_jti: str | None = None, access_exp: int | None = None) -> None:
    r = get_redis()
    if refresh:
        h = sha256(refresh)
        uid = await r.get(f"refresh:{h}")
        await r.delete(f"refresh:{h}")
        if uid:
            await r.srem(f"sessions:{uid}", h)
    if access_jti and access_exp:
        import time
        ttl = max(access_exp - int(time.time()), 1)
        await r.set(f"revoked:{access_jti}", 1, ex=ttl)     # blacklist until the token would have expired anyway


async def revoke_all_sessions(user_id: int) -> None:
    """Used when an admin disables a user or changes their role."""
    r = get_redis()
    for h in await r.smembers(f"sessions:{user_id}"):
        await r.delete(f"refresh:{h}")
    await r.delete(f"sessions:{user_id}")
