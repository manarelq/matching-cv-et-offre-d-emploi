"""Espace candidat : dépôt de candidature, suivi et résultats autorisés."""
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user, require_candidate
from app.models import STATUS_LABELS, Application, ApplicationStatus, Document, Offer, User
from app.models.user import utcnow
from app.schemas.application import CandidateApplicationOut, CandidateResultOut
from app.services.email_service import notify_application_modified, notify_application_received
from app.services.file_storage import absolute_path, delete_application_files, save_document
from app.services.notifications import push
from app.services.processing import mark_processing, process_application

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
        decision=a.decision,
        interview_token=a.interview_token if a.decision == "accepted" else None,
        interview_date=a.interview_date,
        message=a.message, modified_at=a.modified_at,
        can_edit=a.status != ApplicationStatus.PROCESSING and a.decision is None and a.offer.status == "published",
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
    """Enregistre la candidature et lance AUTOMATIQUEMENT la première analyse IA (arrière-plan).
    Les relances suivantes (après modification du dossier) sont faites par l'administrateur."""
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
    push(db, user, "application_received", "Candidature reçue",
         f"Votre candidature « {offer.title} » est enregistrée. L'analyse automatique de votre dossier a démarré.",
         "/candidate")
    mark_processing(db, application)  # statut « en cours » + commit AVANT de lancer la tâche
    db.refresh(application)

    if user.notify_email is not False:
        background_tasks.add_task(
            notify_application_received, user.email, user.full_name, offer.title, settings.admin_email, application.id
        )
    background_tasks.add_task(process_application, application.id)  # premier lancement automatique
    return _candidate_out(application)


@router.put("/{application_id}", response_model=CandidateApplicationOut)
async def update_application(
    application_id: int,
    background_tasks: BackgroundTasks,
    message: str | None = Form(None),
    cv: UploadFile | None = File(None),
    diploma: UploadFile | None = File(None),
    cin: UploadFile | None = File(None),
    user: User = Depends(require_candidate),
    db: Session = Depends(get_db),
):
    """Le candidat modifie son dossier (message et/ou documents). L'ancienne analyse est retirée et la candidature
    repasse « en attente » : c'est l'ADMINISTRATEUR qui relance l'analyse."""
    a = db.get(Application, application_id)
    if not a or a.candidate_id != user.id:
        raise HTTPException(404, "Candidature introuvable.")
    if a.status == ApplicationStatus.PROCESSING:
        raise HTTPException(409, "Une analyse est en cours : attendez sa fin pour modifier votre dossier.")
    if a.decision is not None:
        raise HTTPException(409, "Une décision a déjà été prise : le dossier n'est plus modifiable.")
    if a.offer.status != "published":
        raise HTTPException(409, "L'offre est clôturée : le dossier n'est plus modifiable.")

    new_message = (message or "").strip() or None if message is not None else a.message
    uploads = {k: v for k, v in (("cv", cv), ("diploma", diploma), ("cin", cin)) if v is not None and v.filename}
    if not uploads and new_message == a.message:
        raise HTTPException(422, "Aucune modification à enregistrer.")

    saved: list[str] = []
    old_paths: list[str] = []
    try:
        for doc_type, upload in uploads.items():
            path, original = await save_document(upload, doc_type, a.id)
            saved.append(path)
            for old in [d for d in a.documents if d.type == doc_type]:
                old_paths.append(old.file_path)
                db.delete(old)
            db.add(Document(application_id=a.id, type=doc_type, file_path=path, original_name=original))
        a.message = new_message
        a.status, a.error_message, a.processed_at, a.modified_at = ApplicationStatus.PENDING, None, None, utcnow()
        a.result = a.profile = a.verification = None  # l'ancien score ne correspond plus au dossier
        push(db, user, "application_updated", "Dossier modifié",
             f"Votre candidature « {a.offer.title} » a été modifiée. Le recruteur relancera l'analyse.", "/candidate")
        db.commit()
    except Exception:
        db.rollback()
        for path in saved:
            absolute_path(path).unlink(missing_ok=True)
        raise
    for path in old_paths:
        absolute_path(path).unlink(missing_ok=True)
    db.refresh(a)
    background_tasks.add_task(notify_application_modified, settings.admin_email, user.full_name, a.offer.title, a.id)
    return _candidate_out(a)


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
