"""Recherche d'offres publiées : insensible à la casse et aux accents, multi-mots, avec classement."""
import unicodedata

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Offer


def normalize(text: str | None) -> str:
    """Minuscules + suppression des accents (« Développeur » -> « developpeur »)."""
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFD", text.casefold())
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn")


def _score(offer: Offer, terms: list[str]) -> int | None:
    """Score de pertinence, ou None si un des mots n'est trouvé nulle part (logique ET)."""
    title = normalize(offer.title)
    skills = normalize(" ".join([*(offer.required_skills or []), *(offer.desired_skills or [])]))
    description = normalize(offer.description)
    total = 0
    for term in terms:
        if term in title:
            total += 3 + (2 if title.startswith(term) else 0)
        elif term in skills:
            total += 2
        elif term in description:
            total += 1
        else:
            return None
    return total


def search_offers(db: Session, q: str | None = None, location: str | None = None, limit: int | None = None) -> list[Offer]:
    """Offres publiées filtrées par mots-clés (titre, compétences, description) et ville.

    Sans mot-clé, renvoie les offres les plus récentes.
    """
    offers = db.scalars(
        select(Offer).where(Offer.status == "published").order_by(Offer.published_at.desc())
    ).all()

    loc = normalize(location).strip()
    if loc:
        offers = [o for o in offers if loc in normalize(o.location)]

    terms = normalize(q).split()
    if terms:
        scored = [(s, o) for o in offers if (s := _score(o, terms)) is not None]
        scored.sort(key=lambda pair: pair[0], reverse=True)  # tri stable : à score égal, le plus récent d'abord
        offers = [o for _, o in scored]

    return offers[:limit] if limit else list(offers)
