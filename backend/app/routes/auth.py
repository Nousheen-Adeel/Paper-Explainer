"""Thin HTTP layer: parse request -> call controller -> shape response. No business rules here."""
import jwt
from fastapi import APIRouter, Cookie, Depends, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from ..controllers import auth_controller as ctl
from ..core.config import get_settings
from ..core.database import get_db
from ..core.deps import get_current_user, require_csrf_header
from ..core.middleware import client_ip, rate_limit
from ..core.security import decode_access_token
from ..models import User
from ..views.auth import RefreshIn, AuthOut, LoginIn, RegisterIn, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])
COOKIE = "samajh_refresh"
_bearer = HTTPBearer(auto_error=False)


def _is_mobile(request: Request) -> bool:
    """The Expo app cannot rely on browser cookies, so it asks (header X-Client: mobile) to get the refresh token
    in the JSON body and keeps it in the phone's secure storage (Keychain / Keystore)."""
    return request.headers.get("x-client", "").lower() == "mobile"


def _auth_out(request: Request, response: Response, user, access: str, ttl: int, refresh: str) -> AuthOut:
    out = AuthOut(access_token=access, expires_in=ttl, user=UserOut.model_validate(user))
    if _is_mobile(request):
        out.refresh_token = refresh
    else:
        _set_cookie(response, refresh)
    return out


def _set_cookie(resp: Response, token: str) -> None:
    s = get_settings()
    resp.set_cookie(
        COOKIE, token, max_age=s.refresh_ttl_days * 86400,
        httponly=True,                       # JavaScript can't read it -> XSS can't steal it
        secure=s.cookie_secure,              # HTTPS only in production
        samesite=s.cookie_samesite,          # "lax" when the frontend proxies /api (recommended); "none" only for a separate API domain
        path="/api/v1/auth",                 # the browser sends it only to auth routes
    )


@router.post("/register", response_model=AuthOut, status_code=201,
             dependencies=[Depends(rate_limit("register", 5, 3600))])
async def register(body: RegisterIn, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    user = await ctl.register(db, body.email, body.name, body.password, client_ip(request))
    access, ttl, refresh = await ctl.issue_tokens(user)
    return _auth_out(request, response, user, access, ttl, refresh)


@router.post("/login", response_model=AuthOut, dependencies=[Depends(rate_limit("login", 20, 60))])
async def login(body: LoginIn, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    user = await ctl.login(db, body.email, body.password, client_ip(request))
    access, ttl, refresh = await ctl.issue_tokens(user)
    return _auth_out(request, response, user, access, ttl, refresh)


@router.post("/refresh", response_model=AuthOut,
             dependencies=[Depends(require_csrf_header), Depends(rate_limit("refresh", 60, 60))])
async def refresh(request: Request, response: Response, body: RefreshIn | None = None,
                  db: AsyncSession = Depends(get_db), samajh_refresh: str | None = Cookie(default=None)):
    token = samajh_refresh or (body.refresh_token if body else None)     # cookie (web) or body (mobile)
    user, access, ttl, new_refresh = await ctl.rotate_refresh(db, token)
    return _auth_out(request, response, user, access, ttl, new_refresh)


@router.post("/logout", status_code=204, dependencies=[Depends(require_csrf_header)])
async def logout(response: Response, body: RefreshIn | None = None,
                 creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
                 samajh_refresh: str | None = Cookie(default=None)):
    jti = exp = None
    if creds:
        try:
            d = decode_access_token(creds.credentials)
            jti, exp = d["jti"], d["exp"]
        except jwt.PyJWTError:
            pass
    await ctl.logout(samajh_refresh or (body.refresh_token if body else None), jti, exp)
    response.delete_cookie(COOKIE, path="/api/v1/auth")


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)):
    return user
