"""Site public : consultation et recherche des offres publiées."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Offer
from app.schemas.offer import OfferOut, OfferSuggestion
from app.services.offer_search import search_offers

router = APIRouter(prefix="/offers", tags=["Offres (public)"])


@router.get("", response_model=list[OfferOut])
def list_offers(q: str | None = None, location: str | None = None, db: Session = Depends(get_db)):
    return search_offers(db, q, location)


@router.get("/suggestions", response_model=list[OfferSuggestion])
def suggest_offers(
    q: str | None = None,
    location: str | None = None,
    limit: int = Query(6, ge=1, le=20),
    db: Session = Depends(get_db),
):
    """Suggestions légères pour la barre de recherche.

    Appelée dès le clic dans la barre (q vide -> offres les plus récentes), puis à chaque frappe.
    Déclarée avant « /{offer_id} » pour ne pas être capturée par cette route.
    """
    return search_offers(db, q, location, limit=limit)


@router.get("/{offer_id}", response_model=OfferOut)
def get_offer(offer_id: int, db: Session = Depends(get_db)):
    offer = db.get(Offer, offer_id)
    if not offer or offer.status != "published":
        raise HTTPException(404, "Offre introuvable.")
    return offer
