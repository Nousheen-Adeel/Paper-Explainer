"""Reusable FastAPI dependencies: who is calling, and are they allowed?"""
import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import User
from .database import get_db
from .redis import get_redis
from .security import decode_access_token

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Validates the Bearer access token on every request:
    signature + expiry -> not revoked (logout) -> user still exists and is active."""
    if not creds:
        raise HTTPException(401, "not_authenticated")
    try:
        data = decode_access_token(creds.credentials)
    except jwt.PyJWTError:
        raise HTTPException(401, "invalid_token")
    if await get_redis().exists(f"revoked:{data['jti']}"):
        raise HTTPException(401, "token_revoked")
    user = await db.get(User, int(data["sub"]))
    if not user or not user.is_active:
        # Checked against the DB every time so "disable user" takes effect immediately,
        # not when their token happens to expire.
        raise HTTPException(401, "account_disabled")
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    """Role check happens on the server from the DB row, never from anything the client sends."""
    if user.role != "admin":
        raise HTTPException(403, "admin_only")
    return user


def require_csrf_header(request: Request) -> None:
    """The refresh cookie is sent automatically by browsers, so a malicious site could try to
    trigger /refresh or /logout. Browsers cannot add a custom header cross-site without a CORS
    preflight (which our strict CORS list rejects), so demanding this header blocks CSRF."""
    if request.headers.get("x-requested-with") != "samajh":
        raise HTTPException(403, "csrf_check_failed")
