"""Données de démonstration : python -m app.services.seed

Crée l'administrateur, 122 offres publiées et 5 candidats FICTIFS avec leur candidature
« en attente de traitement » (créées directement en base : l'administrateur les lance). Les candidatures déposées
par l'interface, elles, sont analysées automatiquement.
Mot de passe de tous les candidats de démo : Candidat123!
"""
import json
import os
import shutil
from pathlib import Path

from sqlalchemy import select

from app.database import SessionLocal, init_db
from app.main import ensure_admin
from app.models import Application, ApplicationStatus, Document, Offer, User
from app.models.user import utcnow
from app.security import hash_password
from app.services.file_storage import upload_root

DEFAULT_DATA = Path(__file__).resolve().parents[3] / "data"
DATA_DIR = Path(os.getenv("DATA_DIR", DEFAULT_DATA))
DEMO_PASSWORD = "Candidat123!"


def main() -> None:
    init_db()
    ensure_admin()
    offers_meta = json.loads((DATA_DIR / "offers.json").read_text(encoding="utf-8"))
    extra_path = DATA_DIR / "offers_extra.json"
    if extra_path.exists():
        offers_meta.extend(json.loads(extra_path.read_text(encoding="utf-8")))
    candidates_meta = json.loads((DATA_DIR / "candidates.json").read_text(encoding="utf-8"))
    db = SessionLocal()
    try:
        # Ajoute les offres manquantes même si la base contient déjà les 2 offres
        # de la première version. Les doublons sont évités par (titre + ville).
        existing = {(o.title.strip().casefold(), (o.location or "").strip().casefold())
                    for o in db.scalars(select(Offer)).all()}
        offers = list(db.scalars(select(Offer).order_by(Offer.id)).all())
        created = 0
        for meta in offers_meta:
            key = (str(meta.get("title", "")).strip().casefold(),
                   str(meta.get("location", "")).strip().casefold())
            if key in existing:
                continue
            offer = Offer(**meta, status="published", published_at=utcnow())
            db.add(offer)
            offers.append(offer)
            existing.add(key)
            created += 1
        db.flush()

        # Les candidatures de démonstration ne sont créées qu'une seule fois.
        if db.scalar(select(Application).limit(1)):
            db.commit()
            print(f"{created} nouvelles offres ajoutées ; {len(offers)} offres publiées au total.")
            return

        for c in candidates_meta:
            user = User(first_name=c["first"], last_name=c["last"], email=c["email"], phone=c["phone"],
                        password_hash=hash_password(DEMO_PASSWORD), role="candidate")
            db.add(user)
            db.flush()
            application = Application(candidate_id=user.id, offer_id=offers[c["offer_index"]].id,
                                      status=ApplicationStatus.PENDING, message=c["scenario"])
            db.add(application)
            db.flush()
            target = upload_root() / str(application.id)
            target.mkdir(parents=True, exist_ok=True)
            for doc_type, filename in (("cv", "cv.docx"), ("diploma", "diplome.pdf"), ("cin", "cin.pdf")):
                src = DATA_DIR / "samples" / c["key"] / filename
                stored = f"{doc_type}_{src.name}"
                shutil.copy(src, target / stored)
                db.add(Document(application_id=application.id, type=doc_type,
                                file_path=f"{application.id}/{stored}", original_name=filename))
        db.commit()
        print(f"{created} nouvelles offres ajoutées ; {len(offers)} offres publiées au total ; {len(candidates_meta)} candidatures de démonstration créées.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
