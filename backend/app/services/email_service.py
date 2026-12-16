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
        "et l'analyse automatique de votre dossier a démarré. Vous pouvez suivre son avancement depuis votre "
        "espace candidat.\n\n"
        "Cordialement,\nL'équipe recrutement",
    )
    send_email(
        admin_email,
        f"Nouvelle candidature #{application_id} – {offer_title}",
        f"{candidate_name} a déposé une candidature pour « {offer_title} ». "
        "L'analyse automatique a démarré ; le résultat apparaît dans l'espace administrateur.",
    )


def interview_link(token: str) -> str:
    return f"{settings.frontend_url.rstrip('/')}/interview/{token}"


def notify_accepted(candidate_email: str, candidate_name: str, offer_title: str, token: str) -> None:
    """Candidat accepté : email avec le lien du calendrier pour choisir la date d'entretien."""
    send_email(
        candidate_email,
        f"Bonne nouvelle – votre candidature est retenue ({offer_title})",
        f"Bonjour {candidate_name},\n\nNous avons le plaisir de vous informer que votre candidature au poste "
        f"« {offer_title} » a été retenue.\n\n"
        "Merci de choisir la date de votre entretien dans le calendrier ci-dessous "
        "(seuls les jours encore disponibles sont proposés) :\n\n"
        f"{interview_link(token)}\n\n"
        "Vous pourrez modifier votre choix tant qu'il reste des jours disponibles.\n\n"
        "Cordialement,\nL'équipe recrutement",
    )


def notify_rejected(candidate_email: str, candidate_name: str, offer_title: str) -> None:
    send_email(
        candidate_email,
        f"Votre candidature – {offer_title}",
        f"Bonjour {candidate_name},\n\nAprès étude de votre dossier, nous ne pouvons malheureusement pas donner "
        f"suite à votre candidature au poste « {offer_title} ». Nous vous remercions de l'intérêt porté à "
        "notre entreprise et vous souhaitons une bonne continuation.\n\nCordialement,\nL'équipe recrutement",
    )


def notify_interview_booked(candidate_email: str, candidate_name: str, offer_title: str, day_label: str,
                            note: str | None, admin_email: str, email_candidate: bool = True) -> None:
    extra = f"\nPrécision : {note}\n" if note else ""
    if email_candidate:
        send_email(
            candidate_email,
            f"Entretien confirmé – {day_label}",
            f"Bonjour {candidate_name},\n\nVotre entretien pour le poste « {offer_title} » est confirmé le "
            f"{day_label}.{extra}\nL'équipe vous communiquera l'horaire exact.\n\nCordialement,\nL'équipe recrutement",
        )
    send_email(
        admin_email,
        f"Entretien planifié – {candidate_name} ({day_label})",
        f"{candidate_name} a choisi le {day_label} pour son entretien « {offer_title} ».",
    )


def notify_analysis_done(candidate_email: str, candidate_name: str, offer_title: str) -> None:
    send_email(
        candidate_email,
        f"Votre dossier a été analysé – {offer_title}",
        f"Bonjour {candidate_name},\n\nL'analyse de votre candidature au poste « {offer_title} » est terminée. "
        "Vous pouvez consulter votre résultat depuis votre espace candidat. La décision finale appartient au "
        "recruteur.\n\nCordialement,\nL'équipe recrutement",
    )


def notify_application_modified(admin_email: str, candidate_name: str, offer_title: str, application_id: int) -> None:
    send_email(
        admin_email,
        f"Candidature #{application_id} modifiée – {offer_title}",
        f"{candidate_name} a modifié sa candidature pour « {offer_title} ». L'ancienne analyse a été retirée : "
        "relancez l'analyse depuis l'espace administrateur.",
    )
