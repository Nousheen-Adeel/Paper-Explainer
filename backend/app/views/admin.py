from datetime import datetime

from pydantic import BaseModel, Field


class StatsOut(BaseModel):
    users_total: int
    users_active: int
    admins: int
    documents_total: int
    documents_7d: int
    demo_documents: int
    by_type: dict[str, int]
    daily: list[dict]          # [{"day": "2026-12-01", "count": 3}, ...] last 14 days


class UserPatch(BaseModel):
    """Only the fields an admin may change. Anything else in the body is ignored."""
    is_active: bool | None = None
    role: str | None = Field(default=None, pattern="^(user|admin)$")
    monthly_quota: int | None = Field(default=None, ge=0, le=10000)


class AdminDocItem(BaseModel):
    """Admins see document METADATA only. They cannot read a user's paper content (privacy by design)."""
    id: int
    user_email: str
    doc_type: str
    is_demo: bool
    created_at: datetime


class AuditOut(BaseModel):
    id: int
    actor_id: int | None
    action: str
    target: str
    ip: str
    created_at: datetime
