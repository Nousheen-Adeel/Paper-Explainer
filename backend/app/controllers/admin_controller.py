from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import AuditLog, Document, User
from ..views.admin import StatsOut, UserPatch
from . import audit, auth_controller


async def stats(db: AsyncSession) -> StatsOut:
    now = datetime.now(timezone.utc)
    one = lambda q: db.execute(q)
    users_total = (await one(select(func.count(User.id)))).scalar_one()
    users_active = (await one(select(func.count(User.id)).where(User.is_active))).scalar_one()
    admins = (await one(select(func.count(User.id)).where(User.role == "admin"))).scalar_one()
    docs_total = (await one(select(func.count(Document.id)))).scalar_one()
    docs_7d = (await one(select(func.count(Document.id)).where(Document.created_at >= now - timedelta(days=7)))).scalar_one()
    demo = (await one(select(func.count(Document.id)).where(Document.is_demo))).scalar_one()
    by_type = dict((await one(select(Document.doc_type, func.count(Document.id)).group_by(Document.doc_type))).all())

    # last 14 days, grouped in Python (works the same on SQLite and PostgreSQL)
    since = now - timedelta(days=13)
    rows = (await one(select(Document.created_at).where(Document.created_at >= since.replace(hour=0, minute=0, second=0)))).scalars()
    counts: dict[str, int] = {}
    for ts in rows:
        counts[ts.date().isoformat()] = counts.get(ts.date().isoformat(), 0) + 1
    daily = [{"day": (since + timedelta(days=i)).date().isoformat(),
              "count": counts.get((since + timedelta(days=i)).date().isoformat(), 0)} for i in range(14)]
    return StatsOut(users_total=users_total, users_active=users_active, admins=admins, documents_total=docs_total,
                    documents_7d=docs_7d, demo_documents=demo, by_type=by_type, daily=daily)


async def list_users(db: AsyncSession, q: str, page: int, page_size: int):
    stmt = select(User)
    if q:
        like = f"%{q.lower()}%"      # parameterised by the ORM: safe from SQL injection
        stmt = stmt.where(or_(func.lower(User.email).like(like), func.lower(User.name).like(like)))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    items = (await db.execute(stmt.order_by(User.id.desc()).offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return items, total


async def update_user(db: AsyncSession, admin: User, user_id: int, patch: UserPatch, ip: str) -> User:
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(404, "not_found")
    # Guard rail: an admin must not lock themselves out (disable/demote own account).
    if user.id == admin.id and (patch.is_active is False or (patch.role and patch.role != "admin")):
        raise HTTPException(400, "cannot_modify_self")
    changed = []
    for field in ("is_active", "role", "monthly_quota"):
        value = getattr(patch, field)
        if value is not None and getattr(user, field) != value:
            setattr(user, field, value)
            changed.append(f"{field}={value}")
    await db.commit()
    if "is_active=False" in changed or any(c.startswith("role=") for c in changed):
        await auth_controller.revoke_all_sessions(user.id)       # kick them out right now
    if changed:
        await audit.log(db, "admin.user.update", admin.id, f"user:{user.id} " + ",".join(changed), ip)
    return user


async def delete_user(db: AsyncSession, admin: User, user_id: int, ip: str) -> None:
    if user_id == admin.id:
        raise HTTPException(400, "cannot_modify_self")
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(404, "not_found")
    await auth_controller.revoke_all_sessions(user.id)
    await db.delete(user)                       # documents go too (ORM cascade)
    await db.commit()
    await audit.log(db, "admin.user.delete", admin.id, f"user:{user_id}", ip)


async def list_documents(db: AsyncSession, page: int, page_size: int):
    base = select(Document.id, User.email, Document.doc_type, Document.is_demo, Document.created_at).join(User)
    total = (await db.execute(select(func.count(Document.id)))).scalar_one()
    rows = (await db.execute(base.order_by(Document.id.desc()).offset((page - 1) * page_size).limit(page_size))).all()
    return [dict(id=r[0], user_email=r[1], doc_type=r[2], is_demo=r[3], created_at=r[4]) for r in rows], total


async def list_audit(db: AsyncSession, page: int, page_size: int):
    total = (await db.execute(select(func.count(AuditLog.id)))).scalar_one()
    rows = (await db.execute(select(AuditLog).order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return rows, total
