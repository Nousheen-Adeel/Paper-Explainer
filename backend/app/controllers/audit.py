from sqlalchemy.ext.asyncio import AsyncSession

from ..models import AuditLog


async def log(db: AsyncSession, action: str, actor_id: int | None = None, target: str = "", ip: str = "") -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, target=target[:120], ip=ip[:64]))
    await db.commit()
