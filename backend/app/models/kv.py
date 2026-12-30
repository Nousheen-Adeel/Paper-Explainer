from sqlalchemy import Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base


class KVEntry(Base):
    """Tiny key-value table. Used instead of Redis when REDIS_URL is empty (see core/kv.py)."""
    __tablename__ = "kv_store"
    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")
    expires_at: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)   # unix time, None = never
