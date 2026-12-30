from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..controllers import admin_controller as ctl
from ..core.database import get_db
from ..core.deps import require_admin
from ..core.middleware import client_ip
from ..models import User
from ..views.admin import AdminDocItem, AuditOut, StatsOut, UserPatch
from ..views.auth import UserOut
from ..views.common import Page

# One dependency on the router protects EVERY admin route: no endpoint can forget the check.
router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/stats", response_model=StatsOut)
async def stats(db: AsyncSession = Depends(get_db)):
    return await ctl.stats(db)


@router.get("/users", response_model=Page[UserOut])
async def users(q: str = Query("", max_length=80), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                db: AsyncSession = Depends(get_db)):
    items, total = await ctl.list_users(db, q, page, page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.patch("/users/{user_id}", response_model=UserOut)
async def patch_user(user_id: int, body: UserPatch, request: Request,
                     admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    return await ctl.update_user(db, admin, user_id, body, client_ip(request))


@router.delete("/users/{user_id}", status_code=204)
async def remove_user(user_id: int, request: Request,
                      admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    await ctl.delete_user(db, admin, user_id, client_ip(request))


@router.get("/documents", response_model=Page[AdminDocItem])
async def documents(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: AsyncSession = Depends(get_db)):
    items, total = await ctl.list_documents(db, page, page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/audit", response_model=Page[AuditOut])
async def audit(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: AsyncSession = Depends(get_db)):
    items, total = await ctl.list_audit(db, page, page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)
