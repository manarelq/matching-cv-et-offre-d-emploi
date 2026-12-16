"""Choix de la date d'entretien par le candidat accepté (lien personnel reçu par email, sans mot de passe)."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import DECISION_ACCEPTED, Application, InterviewDay
from app.schemas.interview import BookingIn
from app.services.email_service import notify_interview_booked
from app.services.interviews import book_day, booked_counts, day_label, horizon, today
from app.services.notifications import push, wants_email

router = APIRouter(prefix="/interviews", tags=["Entretiens (candidat)"])


def _by_token(db: Session, token: str) -> Application:
    a = db.scalar(select(Application).where(Application.interview_token == token))
    if not a or a.decision != DECISION_ACCEPTED:
        raise HTTPException(404, "Lien invalide ou expiré.")
    return a


@router.get("/{token}")
def get_calendar(token: str, db: Session = Depends(get_db)):
    """Jours proposés. Un jour complet est renvoyé avec available=false (affiché grisé, non cochable)."""
    a = _by_token(db, token)
    start = today()
    counts = booked_counts(db, start)
    days = db.scalars(
        select(InterviewDay).where(InterviewDay.day > start, InterviewDay.day <= horizon()).order_by(InterviewDay.day)
    ).all()
    out = []
    for d in days:
        booked = counts.get(d.day, 0)
        mine = a.interview_date == d.day
        out.append({"date": d.day.isoformat(), "note": d.note, "mine": mine,
                    "available": mine or booked < d.capacity})  # jamais la capacité exacte côté candidat
    return {
        "candidate_name": a.candidate.full_name,
        "offer_title": a.offer.title,
        "booked_date": a.interview_date.isoformat() if a.interview_date else None,
        "days": out,
    }


@router.post("/{token}/book")
def book(token: str, payload: BookingIn, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    a = _by_token(db, token)
    if a.interview_date == payload.date:
        return {"booked_date": payload.date.isoformat()}
    slot = book_day(db, a, payload.date)
    label = day_label(payload.date)
    push(db, a.candidate, "interview_booked", "Entretien confirmé",
         f"Votre entretien « {a.offer.title} » est confirmé le {label}." + (f" {slot.note}" if slot.note else ""),
         "/candidate")
    db.commit()
    background_tasks.add_task(
        notify_interview_booked, a.candidate.email, a.candidate.full_name, a.offer.title,
        label, slot.note, settings.admin_email, wants_email(a.candidate),
    )
    return {"booked_date": payload.date.isoformat()}
