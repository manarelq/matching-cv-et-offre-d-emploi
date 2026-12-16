"""Notifications candidat : dans l'espace candidat et/ou par email, selon ses préférences."""
from sqlalchemy.orm import Session

from app.models import Notification, User


def push(db: Session, user: User, kind: str, title: str, body: str = "", link: str | None = None) -> None:
    """Crée la notification dans l'espace candidat si le candidat l'accepte (pas de commit : à l'appelant)."""
    if user.notify_inapp is False:
        return
    db.add(Notification(user_id=user.id, kind=kind, title=title, body=body, link=link))


def wants_email(user: User) -> bool:
    return user.notify_email is not False
