import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Integer, Text, Enum as SAEnum, Uuid, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class PRStatus(str, enum.Enum):
    pending = "pending"
    generating = "generating"
    ready = "ready"
    skipped = "skipped"


class PR(Base):
    __tablename__ = "prs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    repo: Mapped[str] = mapped_column(String, nullable=False)
    pr_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    author: Mapped[str] = mapped_column(String, nullable=False)
    base_branch: Mapped[str] = mapped_column(String, nullable=False)
    head_branch: Mapped[str] = mapped_column(String, nullable=False)
    diff: Mapped[str] = mapped_column(Text, nullable=False)
    files_changed: Mapped[int] = mapped_column(Integer, default=0)
    additions: Mapped[int] = mapped_column(Integer, default=0)
    deletions: Mapped[int] = mapped_column(Integer, default=0)
    pr_url: Mapped[str] = mapped_column(String, nullable=False)
    merged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    status: Mapped[PRStatus] = mapped_column(SAEnum(PRStatus), default=PRStatus.pending, nullable=False)

    reviews = relationship("Review", back_populates="pr", cascade="all, delete-orphan")
    annotations = relationship("Annotation", back_populates="pr", cascade="all, delete-orphan")
