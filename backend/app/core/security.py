"""Password hashing + token helpers. No HTTP code here, only crypto."""
import asyncio
import hashlib
import secrets
import time
import uuid

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError

from .config import get_settings

# Argon2id is the current OWASP-recommended password hash (memory-hard, resists GPU cracking).
_ph = PasswordHasher()
# A real hash of a random string: verified when the email doesn't exist so that
# "unknown email" and "wrong password" take the same time (prevents user enumeration by timing).
_DUMMY_HASH = _ph.hash(secrets.token_urlsafe(16))


def _hash(password: str) -> str:
    return _ph.hash(password)


def _verify(password: str, hashed: str | None) -> bool:
    try:
        return _ph.verify(hashed or _DUMMY_HASH, password) and hashed is not None
    except (VerifyMismatchError, InvalidHashError):
        return False


# Argon2 is deliberately slow (~50-100 ms of CPU). Run it in a worker thread so one login never
# freezes the event loop for every other request (k6 load test showed exactly this problem).
async def hash_password(password: str) -> str:
    return await asyncio.to_thread(_hash, password)


async def verify_password(password: str, hashed: str | None) -> bool:
    return await asyncio.to_thread(_verify, password, hashed)


def password_problems(password: str) -> list[str]:
    """Simple strength rules (length matters most). Returned as machine codes the UI translates."""
    out = []
    if len(password) < 10:
        out.append("too_short")
    if password.lower() == password or password.upper() == password:
        out.append("needs_mixed_case")
    if not any(ch.isdigit() for ch in password):
        out.append("needs_digit")
    return out


def create_access_token(user_id: int, role: str) -> tuple[str, str, int]:
    """Returns (jwt, jti, exp). jti lets us revoke a single token on logout."""
    s = get_settings()
    jti = uuid.uuid4().hex
    exp = int(time.time()) + s.access_ttl_min * 60
    token = jwt.encode({"sub": str(user_id), "role": role, "jti": jti, "exp": exp, "typ": "access"},
                       s.secret_key, algorithm="HS256")
    return token, jti, exp


def decode_access_token(token: str) -> dict:
    data = jwt.decode(token, get_settings().secret_key, algorithms=["HS256"])  # raises on bad/expired
    if data.get("typ") != "access":
        raise jwt.InvalidTokenError("wrong token type")
    return data


def new_refresh_token() -> str:
    """Opaque random token (not a JWT): we store only its SHA-256 in Redis, so a Redis leak is harmless."""
    return secrets.token_urlsafe(48)


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()
