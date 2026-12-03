"""Espace candidat : dépôt de candidature, suivi et résultats autorisés."""
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user, require_candidate
from app.models import STATUS_LABELS, Application, ApplicationStatus, Document, Offer, User
from app.schemas.application import CandidateApplicationOut, CandidateResultOut
from app.services.email_service import notify_application_received
from app.services.file_storage import absolute_path, delete_application_files, save_document

router = APIRouter(prefix="/applications", tags=["Candidatures (candidat)"])

_CONFORMITY_MESSAGES = {
    "conforme": "Votre dossier est conforme.",
    "à vérifier": "Certaines informations de votre dossier seront vérifiées par le recruteur.",
    "non conforme": "Des vérifications complémentaires seront menées par le recruteur.",
}


def _candidate_out(a: Application) -> CandidateApplicationOut:
    done = a.status == ApplicationStatus.DONE and a.result is not None
    return CandidateApplicationOut(
        id=a.id, offer_id=a.offer_id, offer_title=a.offer.title, status=a.status,
        status_label=STATUS_LABELS[a.status], created_at=a.created_at,
        error_message="Une erreur est survenue pendant l'analyse ; le recruteur a été informé." if a.status == ApplicationStatus.ERROR else None,
        global_score=a.result.global_score if done else None,
    )


@router.post("", response_model=CandidateApplicationOut, status_code=201)
async def submit_application(
    background_tasks: BackgroundTasks,
    offer_id: int = Form(...),
    message: str | None = Form(None),
    cv: UploadFile = File(...),
    diploma: UploadFile = File(...),
    cin: UploadFile = File(...),
    user: User = Depends(require_candidate),
    db: Session = Depends(get_db),
):
    """Enregistre la candidature (statut « en attente de traitement »). Ne lance AUCUNE analyse IA."""
    offer = db.get(Offer, offer_id)
    if not offer or offer.status != "published":
        raise HTTPException(404, "Offre introuvable ou clôturée.")
    if db.scalar(select(Application).where(Application.candidate_id == user.id, Application.offer_id == offer_id)):
        raise HTTPException(409, "Vous avez déjà postulé à cette offre.")

    application = Application(candidate_id=user.id, offer_id=offer_id, status=ApplicationStatus.PENDING,
                              message=(message or None))
    db.add(application)
    db.flush()  # obtient l'id pour le dossier de stockage
    try:
        for doc_type, upload in (("cv", cv), ("diploma", diploma), ("cin", cin)):
            path, original = await save_document(upload, doc_type, application.id)
            db.add(Document(application_id=application.id, type=doc_type, file_path=path, original_name=original))
        db.commit()
    except Exception:
        db.rollback()
        delete_application_files(application.id)
        raise
    db.refresh(application)

    background_tasks.add_task(
        notify_application_received, user.email, user.full_name, offer.title, settings.admin_email, application.id
    )
    return _candidate_out(application)


@router.get("/me", response_model=list[CandidateApplicationOut])
def my_applications(user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Application).where(Application.candidate_id == user.id).order_by(Application.created_at.desc())
    ).all()
    return [_candidate_out(a) for a in rows]


@router.get("/{application_id}/result", response_model=CandidateResultOut)
def my_result(application_id: int, user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    a = db.get(Application, application_id)
    if not a or a.candidate_id != user.id:  # 404 volontaire : on ne révèle pas l'existence d'autres dossiers
        raise HTTPException(404, "Candidature introuvable.")
    out = CandidateResultOut(application_id=a.id, offer_title=a.offer.title, status=a.status,
                             status_label=STATUS_LABELS[a.status])
    if a.status == ApplicationStatus.DONE and a.result:
        out.global_score = a.result.global_score
        out.matched_skills = a.result.matched_skills or []
        out.missing_skills = a.result.missing_skills or []
        level = (a.verification.data if a.verification else {}).get("conformity_level")
        out.documents_conformity = _CONFORMITY_MESSAGES.get(level)
    return out


@router.get("/{application_id}/documents/{document_id}")
def download_document(application_id: int, document_id: int, user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    """Accès limité au candidat propriétaire et à l'administrateur."""
    a = db.get(Application, application_id)
    if not a or (user.role != "admin" and a.candidate_id != user.id):
        raise HTTPException(404, "Document introuvable.")
    doc = db.get(Document, document_id)
    if not doc or doc.application_id != a.id:
        raise HTTPException(404, "Document introuvable.")
    path = absolute_path(doc.file_path)
    if not path.exists():
        raise HTTPException(404, "Fichier absent du stockage.")
    return FileResponse(path, filename=doc.original_name)
