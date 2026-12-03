"""Espace administrateur : offres, candidatures, déclenchement du workflow IA, rapports."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import STATUS_LABELS, AnalysisResult, Application, ApplicationStatus, Offer, User
from app.models.user import utcnow
from app.schemas.application import AdminApplicationOut, DocumentOut, OfferRef, PersonRef, ProcessRequest
from app.schemas.offer import OfferIn, OfferOut, OfferUpdate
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
        message=a.message,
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
    return [_app_out(a) for a in db.scalars(query).all()]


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
