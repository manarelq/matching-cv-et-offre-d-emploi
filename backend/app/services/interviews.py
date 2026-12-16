"""Calendrier d'entretiens : jours ouverts, capacité, réservation."""
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Application, InterviewDay
from app.models.user import utcnow

HORIZON_DAYS = 180
_MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
           "novembre", "décembre"]
_DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def today() -> date:
    return utcnow().date()


def day_label(d: date) -> str:
    return f"{_DAYS[d.weekday()]} {d.day} {_MONTHS[d.month - 1]} {d.year}"


def booked_counts(db: Session, start: date) -> dict[date, int]:
    rows = db.execute(
        select(Application.interview_date, func.count()).where(Application.interview_date >= start)
        .group_by(Application.interview_date)
    ).all()
    return {d: n for d, n in rows}


def book_day(db: Session, application: Application, day: date) -> InterviewDay:
    """Réserve `day` pour la candidature. Refuse un jour fermé, passé ou complet."""
    if day <= today():
        raise HTTPException(400, "Cette date est passée ou trop proche : choisissez un jour à venir.")
    slot = db.get(InterviewDay, day)
    if slot is None:
        raise HTTPException(409, "Ce jour n'est pas ouvert aux entretiens.")
    if application.interview_date != day:
        taken = db.scalar(select(func.count()).select_from(Application).where(Application.interview_date == day))
        if taken >= slot.capacity:
            raise HTTPException(409, "Ce jour est complet : choisissez un autre jour disponible.")
    application.interview_date = day
    application.interview_booked_at = utcnow()
    db.commit()
    return slot


def horizon() -> date:
    return today() + timedelta(days=HORIZON_DAYS)
