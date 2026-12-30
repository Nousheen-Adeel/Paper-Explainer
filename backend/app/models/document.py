from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base
from .user import utcnow


class Document(Base):
    """One explained paper. We store only the RESULT (translated text), never the uploaded photo."""
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    doc_type: Mapped[str] = mapped_column(String(20), index=True)   # bill | lab | book | other
    title: Mapped[str] = mapped_column(String(200))
    result: Mapped[dict] = mapped_column(JSON)                       # the trilingual ExplainResult
    is_demo: Mapped[bool] = mapped_column(default=False)             # true when produced without a real AI key
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    user = relationship("User", back_populates="documents")
