from datetime import datetime

from sqlalchemy import JSON, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import utcnow

OFFER_STATUSES = ("draft", "published", "closed")


class Offer(Base):
    __tablename__ = "offers"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    degree_required: Mapped[str | None] = mapped_column(String(200), nullable=True)
    experience_years: Mapped[float] = mapped_column(default=0)
    required_skills: Mapped[list] = mapped_column(JSON, default=list)
    desired_skills: Mapped[list] = mapped_column(JSON, default=list)
    languages: Mapped[list] = mapped_column(JSON, default=list)
    other_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    location: Mapped[str | None] = mapped_column(String(150), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    applications = relationship("Application", back_populates="offer")
    structured = relationship(
        "StructuredRequirements", back_populates="offer", uselist=False, cascade="all, delete-orphan"
    )
