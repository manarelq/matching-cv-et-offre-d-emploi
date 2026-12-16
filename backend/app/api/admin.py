"""Espace administrateur : offres, candidatures, déclenchement du workflow IA, rapports."""
import secrets
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import (
    DECISION_ACCEPTED, DECISION_REJECTED, STATUS_LABELS, AnalysisResult, Application, ApplicationStatus,
    InterviewDay, Offer, User,
)
from app.models.user import utcnow
from app.schemas.application import AdminApplicationOut, DocumentOut, OfferRef, PersonRef, ProcessRequest
from app.schemas.interview import InterviewDaysIn
from app.schemas.offer import OfferIn, OfferOut, OfferUpdate
from app.services.email_service import notify_accepted, notify_rejected
from app.services.interviews import booked_counts, horizon, today
from app.services.notifications import push, wants_email
from app.services.processing import mark_processing, process_application

router = APIRouter(prefix="/admin", tags=["Administration"], dependencies=[Depends(require_admin)])


# ------------------------------------------------------------------ offres
def _get_offer(db: Session, offer_id: int) -> Offer:
    offer = db.get(Offer, offer_id)
    if not offer:
        raise HTTPException(404, "Offre introuvable.")
    return offer


@router.get("/offers", response_model=list[OfferOut])
def admin_list_offers(db: Session = Depends(get_db)):
    return db.scalars(select(Offer).order_by(Offer.created_at.desc())).all()


@router.post("/offers", response_model=OfferOut, status_code=201)
def create_offer(payload: OfferIn, db: Session = Depends(get_db)):
    """Crée une offre en brouillon."""
    offer = Offer(**payload.model_dump(), status="draft")
    db.add(offer)
    db.commit()
    db.refresh(offer)
    return offer


@router.get("/offers/applicants")
def offers_applicants(db: Session = Depends(get_db)):
    """Pour chaque offre : nombre de candidats et aperçu des premiers (affiché à côté de l'offre)."""
    out: dict[int, dict] = {}
    rows = db.scalars(select(Application).order_by(Application.created_at.desc())).all()
    for a in rows:
        info = out.setdefault(a.offer_id, {"count": 0, "accepted": 0, "preview": []})
        info["count"] += 1
        info["accepted"] += a.decision == DECISION_ACCEPTED
        if len(info["preview"]) < 4:
            info["preview"].append(a.candidate.full_name)
    return out


@router.get("/offers/{offer_id}", response_model=OfferOut)
def admin_get_offer(offer_id: int, db: Session = Depends(get_db)):
    return _get_offer(db, offer_id)


@router.put("/offers/{offer_id}", response_model=OfferOut)
def update_offer(offer_id: int, payload: OfferUpdate, db: Session = Depends(get_db)):
    offer = _get_offer(db, offer_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(offer, field, value)
    db.commit()
    db.refresh(offer)
    return offer


@router.post("/offers/{offer_id}/publish", response_model=OfferOut)
def publish_offer(offer_id: int, db: Session = Depends(get_db)):
    offer = _get_offer(db, offer_id)
    if offer.status == "published":
        raise HTTPException(409, "L'offre est déjà publiée.")
    offer.status, offer.published_at, offer.closed_at = "published", utcnow(), None
    db.commit()
    db.refresh(offer)
    return offer


@router.post("/offers/{offer_id}/close", response_model=OfferOut)
def close_offer(offer_id: int, db: Session = Depends(get_db)):
    offer = _get_offer(db, offer_id)
    if offer.status != "published":
        raise HTTPException(409, "Seule une offre publiée peut être clôturée.")
    offer.status, offer.closed_at = "closed", utcnow()
    db.commit()
    db.refresh(offer)
    return offer


# ------------------------------------------------------------ candidatures
def _app_out(a: Application) -> AdminApplicationOut:
    return AdminApplicationOut(
        id=a.id,
        candidate=PersonRef(id=a.candidate.id, name=a.candidate.full_name, email=a.candidate.email),
        offer=OfferRef(id=a.offer.id, title=a.offer.title),
        status=a.status, status_label=STATUS_LABELS[a.status], created_at=a.created_at,
        processed_at=a.processed_at, error_message=a.error_message,
        global_score=a.result.global_score if a.result else None,
        conformity_level=(a.verification.data or {}).get("conformity_level") if a.verification else None,
        documents=[DocumentOut(id=d.id, type=d.type, original_name=d.original_name) for d in a.documents],
        message=a.message, decision=a.decision, decided_at=a.decided_at, interview_date=a.interview_date,
        modified_at=a.modified_at,
    )


def _get_application(db: Session, application_id: int) -> Application:
    a = db.get(Application, application_id)
    if not a:
        raise HTTPException(404, "Candidature introuvable.")
    return a


def _launch(db: Session, a: Application, background_tasks: BackgroundTasks, allowed: tuple[str, ...]) -> None:
    if a.status not in allowed:
        raise HTTPException(409, f"Action impossible : la candidature est « {STATUS_LABELS[a.status]} ».")
    mark_processing(db, a)  # statut « en cours » + commit AVANT de lancer la tâche
    background_tasks.add_task(process_application, a.id)


@router.get("/applications", response_model=list[AdminApplicationOut])
def admin_list_applications(status: str | None = None, offer_id: int | None = None, db: Session = Depends(get_db)):
    query = select(Application).order_by(Application.created_at.desc())
    if status:
        query = query.where(Application.status == status)
    if offer_id:
        query = query.where(Application.offer_id == offer_id)
    rows = list(db.scalars(query).all())
    # Classement : du plus grand score au plus petit ; les dossiers sans score (non analysés) en dernier.
    rows.sort(key=lambda a: (a.result is None, -(a.result.global_score if a.result else 0)))
    return [_app_out(a) for a in rows]


@router.post("/applications/process")
def process_batch(payload: ProcessRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Traitement par lot : lance l'analyse des candidatures sélectionnées."""
    started, skipped = [], []
    for app_id in dict.fromkeys(payload.application_ids):
        a = db.get(Application, app_id)
        if a is None:
            skipped.append({"id": app_id, "reason": "introuvable"})
        elif a.status not in (ApplicationStatus.PENDING, ApplicationStatus.ERROR):
            skipped.append({"id": app_id, "reason": STATUS_LABELS[a.status]})
        else:
            _launch(db, a, background_tasks, (ApplicationStatus.PENDING, ApplicationStatus.ERROR))
            started.append(app_id)
    return {"started": started, "skipped": skipped}


@router.get("/applications/{application_id}", response_model=AdminApplicationOut)
def admin_get_application(application_id: int, db: Session = Depends(get_db)):
    return _app_out(_get_application(db, application_id))


@router.post("/applications/{application_id}/process", response_model=AdminApplicationOut)
def process_one(application_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Déclenchement EXPLICITE du workflow IA (jamais automatique au dépôt)."""
    a = _get_application(db, application_id)
    _launch(db, a, background_tasks, (ApplicationStatus.PENDING,))
    return _app_out(a)


@router.post("/applications/{application_id}/retry", response_model=AdminApplicationOut)
def retry_one(application_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    a = _get_application(db, application_id)
    _launch(db, a, background_tasks, (ApplicationStatus.ERROR,))
    return _app_out(a)


@router.get("/applications/{application_id}/report")
def get_report(application_id: int, db: Session = Depends(get_db)):
    """Rapport complet (réservé à l'administrateur)."""
    a = _get_application(db, application_id)
    if not a.result:
        raise HTTPException(409, "Aucun rapport : l'analyse n'a pas encore été réalisée.")
    return {
        "application": _app_out(a),
        "requirements": a.offer.structured.data if a.offer.structured else None,
        "profile": a.profile.data if a.profile else None,
        "verification": a.verification.data if a.verification else None,
        "analysis": {
            "global_score": a.result.global_score, "breakdown": a.result.breakdown,
            "matched_skills": a.result.matched_skills, "missing_skills": a.result.missing_skills,
            "trace": a.result.trace, "analysed_at": a.result.created_at,
        },
        "report": a.result.report,
    }


def _decide(db: Session, a: Application, decision: str) -> None:
    if a.status == ApplicationStatus.PROCESSING:
        raise HTTPException(409, "Analyse en cours : attendez la fin du traitement avant de décider.")
    a.decision, a.decided_at = decision, utcnow()
    if decision == DECISION_ACCEPTED:
        a.interview_token = a.interview_token or secrets.token_urlsafe(24)
    else:
        a.interview_date = a.interview_booked_at = None  # libère le jour réservé
    db.commit()
    db.refresh(a)


@router.post("/applications/{application_id}/accept", response_model=AdminApplicationOut)
def accept_application(application_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Accepte le candidat et lui envoie automatiquement le calendrier pour choisir sa date d'entretien."""
    a = _get_application(db, application_id)
    if a.decision == DECISION_ACCEPTED:
        raise HTTPException(409, "Ce candidat est déjà accepté.")
    _decide(db, a, DECISION_ACCEPTED)
    cand = a.candidate
    push(db, cand, "accepted", "Votre candidature est retenue",
         f"Bonne nouvelle ! Choisissez la date de votre entretien pour « {a.offer.title} » dans le calendrier.",
         f"/interview/{a.interview_token}")
    db.commit()
    if wants_email(cand):
        background_tasks.add_task(notify_accepted, cand.email, cand.full_name, a.offer.title, a.interview_token)
    return _app_out(a)


@router.post("/applications/{application_id}/reject", response_model=AdminApplicationOut)
def reject_application(application_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    a = _get_application(db, application_id)
    if a.decision == DECISION_REJECTED:
        raise HTTPException(409, "Ce candidat est déjà refusé.")
    _decide(db, a, DECISION_REJECTED)
    cand = a.candidate
    push(db, cand, "rejected", "Candidature non retenue",
         f"Votre candidature « {a.offer.title} » n'a pas été retenue. Merci de l'intérêt porté à notre entreprise.",
         "/candidate")
    db.commit()
    if wants_email(cand):
        background_tasks.add_task(notify_rejected, cand.email, cand.full_name, a.offer.title)
    return _app_out(a)


# --------------------------------------------------------- calendrier d'entretiens
@router.get("/interviews")
def list_interview_days(db: Session = Depends(get_db)):
    """Jours ouverts (à partir d'aujourd'hui) avec capacité, nombre de réservations et candidats inscrits."""
    start = today()
    days = db.scalars(select(InterviewDay).where(InterviewDay.day >= start).order_by(InterviewDay.day)).all()
    booked: dict[date, list[Application]] = {}
    for a in db.scalars(select(Application).where(Application.interview_date >= start)).all():
        booked.setdefault(a.interview_date, []).append(a)
    return [
        {
            "date": d.day.isoformat(), "capacity": d.capacity, "note": d.note,
            "booked": len(booked.get(d.day, [])), "full": len(booked.get(d.day, [])) >= d.capacity,
            "candidates": [
                {"application_id": a.id, "name": a.candidate.full_name, "offer_title": a.offer.title}
                for a in booked.get(d.day, [])
            ],
        }
        for d in days
    ]


@router.put("/interviews/days")
def set_interview_days(payload: InterviewDaysIn, db: Session = Depends(get_db)):
    """Ouvre (ou met à jour) un ensemble de jours avec une capacité. Refuse une capacité < réservations."""
    start, counts = today(), booked_counts(db, today())
    for d in set(payload.dates):
        if d <= start:
            raise HTTPException(400, "Seuls les jours à venir peuvent être ouverts.")
        if d > horizon():
            raise HTTPException(400, "Date trop lointaine (maximum 6 mois).")
        if counts.get(d, 0) > payload.capacity:
            raise HTTPException(409, f"Le {d.isoformat()} compte déjà {counts[d]} entretien(s) : capacité trop basse.")
    for d in set(payload.dates):
        slot = db.get(InterviewDay, d)
        if slot:
            slot.capacity, slot.note = payload.capacity, payload.note
        else:
            db.add(InterviewDay(day=d, capacity=payload.capacity, note=payload.note))
    db.commit()
    return {"updated": len(set(payload.dates))}


@router.delete("/interviews/days/{day}", status_code=204)
def close_interview_day(day: date, db: Session = Depends(get_db)):
    slot = db.get(InterviewDay, day)
    if not slot:
        raise HTTPException(404, "Jour introuvable.")
    if booked_counts(db, day).get(day, 0):
        raise HTTPException(409, "Des candidats ont déjà réservé ce jour : impossible de le fermer.")
    db.delete(slot)
    db.commit()


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    """Mini tableau de bord (bonus)."""
    by_status = dict(db.execute(select(Application.status, func.count()).group_by(Application.status)).all())
    avg = db.scalar(select(func.avg(AnalysisResult.global_score)))
    return {
        "applications_by_status": {s: by_status.get(s, 0) for s in STATUS_LABELS},
        "average_score": round(avg, 1) if avg is not None else None,
        "offers_published": db.scalar(select(func.count()).select_from(Offer).where(Offer.status == "published")),
        "candidates": db.scalar(select(func.count()).select_from(User).where(User.role == "candidate")),
    }
