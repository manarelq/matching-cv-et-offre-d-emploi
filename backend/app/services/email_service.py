"""Envoi d'emails (SMTP / Mailtrap). Sans SMTP_HOST, les emails sont simulés dans les logs."""
import logging
import smtplib
from email.message import EmailMessage

from app.config import settings

log = logging.getLogger(__name__)


def send_email(to: str, subject: str, body: str) -> None:
    """Ne lève jamais d'exception : un email raté ne doit pas faire échouer une candidature."""
    if not settings.smtp_host:
        log.info("[EMAIL simulé] À: %s | Objet: %s\n%s", to, subject, body)
        return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = settings.smtp_from, to, subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
    except Exception:  # noqa: BLE001
        log.exception("Échec d'envoi d'email à %s", to)


def notify_application_received(candidate_email: str, candidate_name: str, offer_title: str,
                                admin_email: str, application_id: int) -> None:
    send_email(
        candidate_email,
        f"Candidature reçue – {offer_title}",
        f"Bonjour {candidate_name},\n\nVotre candidature au poste « {offer_title} » a bien été enregistrée "
        "(statut : en attente de traitement). Vous pouvez suivre son avancement depuis votre espace candidat.\n\n"
        "Cordialement,\nL'équipe recrutement",
    )
    send_email(
        admin_email,
        f"Nouvelle candidature #{application_id} – {offer_title}",
        f"{candidate_name} a déposé une candidature pour « {offer_title} ». "
        "Elle est en attente de traitement dans l'espace administrateur.",
    )
