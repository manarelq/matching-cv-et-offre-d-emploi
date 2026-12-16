"""Exécution du workflow IA pour une candidature (tâche d'arrière-plan)."""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.agents.orchestrator import run_workflow
from app.database import SessionLocal
from app.models import (
    AnalysisResult, Application, ApplicationStatus, DocumentVerification, ExtractedProfile,
    StructuredRequirements,
)
from app.models.user import utcnow
from app.services.document_reader import DocumentReadError, read_document
from app.services.email_service import notify_analysis_done
from app.services.file_storage import DOC_LABELS, absolute_path
from app.services.notifications import push, wants_email

log = logging.getLogger(__name__)


def offer_to_dict(offer) -> dict:
    return {
        "title": offer.title, "description": offer.description, "degree_required": offer.degree_required,
        "experience_years": offer.experience_years, "required_skills": offer.required_skills or [],
        "desired_skills": offer.desired_skills or [], "languages": offer.languages or [],
        "other_requirements": offer.other_requirements,
    }


def _upsert(db: Session, model, key_field: str, key_value: int, **values):
    row = db.get(model, key_value)
    if row is None:
        row = model(**{key_field: key_value}, **values)
        db.add(row)
    else:
        for k, v in values.items():
            setattr(row, k, v)
    return row


def _notify_done(db: Session, application: Application) -> None:
    """Prévient le candidat (espace candidat et/ou email). Ne doit jamais faire échouer l'analyse."""
    try:
        user, title = application.candidate, application.offer.title
        push(db, user, "analysis_done", "Votre dossier a été analysé",
             f"L'analyse de votre candidature « {title} » est terminée : consultez votre résultat.", "/candidate")
        db.commit()
        if wants_email(user):
            notify_analysis_done(user.email, user.full_name, title)
    except Exception:  # noqa: BLE001
        db.rollback()
        log.exception("Notification de fin d'analyse impossible (candidature %s)", application.id)


def mark_processing(db: Session, application: Application) -> None:
    application.status = ApplicationStatus.PROCESSING
    application.error_message = None
    db.commit()


def process_application(application_id: int) -> None:
    """Point d'entrée de la tâche d'arrière-plan (ouvre sa propre session)."""
    db = SessionLocal()
    try:
        application = db.get(Application, application_id)
        if application is None or application.status != ApplicationStatus.PROCESSING:
            return

        texts: dict[str, str] = {}
        by_type = {d.type: d for d in application.documents}
        for doc_type in ("cv", "diploma", "cin"):
            doc = by_type.get(doc_type)
            if doc is None:
                raise DocumentReadError(f"Document manquant : {DOC_LABELS[doc_type]}.")
            texts[doc_type] = read_document(absolute_path(doc.file_path), doc.original_name)

        state = run_workflow(offer_to_dict(application.offer), texts["cv"], texts["diploma"], texts["cin"])

        _upsert(db, StructuredRequirements, "offer_id", application.offer_id, data=state["requirements"])
        _upsert(db, ExtractedProfile, "application_id", application.id, data=state["profile"])
        _upsert(db, DocumentVerification, "application_id", application.id, data=state["verification"])
        match = state["matching"]
        _upsert(
            db, AnalysisResult, "application_id", application.id,
            global_score=match["global_score"], breakdown=match["breakdown"],
            matched_skills=match["matched_required_skills"] + match["matched_desired_skills"],
            missing_skills=match["missing_required_skills"] + match["missing_desired_skills"],
            report={**state["report"], "matching": {k: v for k, v in match.items() if k != "breakdown"}},
            trace=state["trace"], created_at=utcnow(),
        )
        application.status = ApplicationStatus.DONE
        application.error_message = None
        application.processed_at = utcnow()
        db.commit()
        log.info("Candidature %s analysée : %s/100", application_id, match["global_score"])
        _notify_done(db, application)
    except Exception as exc:  # noqa: BLE001 - toute erreur doit finir en statut « Erreur de traitement »
        db.rollback()
        log.exception("Échec du traitement de la candidature %s", application_id)
        message = str(exc) if isinstance(exc, DocumentReadError) else f"Erreur inattendue : {exc.__class__.__name__}"
        application = db.get(Application, application_id)
        if application is not None:
            application.status = ApplicationStatus.ERROR
            application.error_message = message[:500]
            db.commit()
    finally:
        db.close()


def recover_interrupted() -> int:
    """Au démarrage : une candidature restée « en cours » (serveur arrêté) passe en erreur, relançable."""
    db = SessionLocal()
    try:
        stuck = db.query(Application).filter(Application.status == ApplicationStatus.PROCESSING).all()
        for a in stuck:
            a.status = ApplicationStatus.ERROR
            a.error_message = "Traitement interrompu (redémarrage du serveur). Vous pouvez relancer l'analyse."
        db.commit()
        return len(stuck)
    finally:
        db.close()
