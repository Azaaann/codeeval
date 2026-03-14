import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Integer, Text, DateTime, ForeignKey, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Annotation(Base):
    __tablename__ = "annotations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    pr_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("prs.id", ondelete="CASCADE"), nullable=False)
    annotator_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False)
    preferred_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("reviews.id"), nullable=True)
    rejected_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("reviews.id"), nullable=True)
    both_bad: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    time_spent_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    pr = relationship("PR", back_populates="annotations")
    annotator = relationship("User")
    preferred = relationship("Review", foreign_keys=[preferred_id])
    rejected = relationship("Review", foreign_keys=[rejected_id])
