from datetime import date

from sqlalchemy import Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class InterviewDay(Base):
    """Jour ouvert aux entretiens. Un jour est « complet » quand le nombre de réservations atteint la capacité."""

    __tablename__ = "interview_days"

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    capacity: Mapped[int] = mapped_column(Integer, default=3)
    note: Mapped[str | None] = mapped_column(String(200), nullable=True)  # ex. « 10h–16h, visio »
