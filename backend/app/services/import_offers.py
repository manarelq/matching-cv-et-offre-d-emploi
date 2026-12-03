"""Import en masse d'offres : python -m app.services.import_offers <fichier.json|fichier.csv> [--draft]

Fonctionne sur une base DÉJÀ peuplée (contrairement à seed.py qui s'arrête si des offres existent).
- JSON : liste d'objets au format de data/offers.json.
- CSV  : en-têtes = champs de l'offre ; les listes (required_skills, desired_skills, languages)
         sont séparées par « ; » ou « | » (ex. « Python;SQL;Power BI »).
Les doublons (même titre + même ville) sont ignorés : on peut relancer la commande sans risque.
Par défaut les offres sont publiées ; avec --draft elles sont créées en brouillon.
"""
import csv
import json
import re
import sys
from pathlib import Path

from sqlalchemy import select

from app.database import SessionLocal, init_db
from app.models import Offer
from app.models.user import utcnow
from app.services.offer_search import normalize

LIST_FIELDS = ("required_skills", "desired_skills", "languages")
FIELDS = ("title", "description", "degree_required", "experience_years", "required_skills",
          "desired_skills", "languages", "other_requirements", "location")


def _split(value) -> list[str]:
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [p.strip() for p in re.split(r"[;|]", str(value or "")) if p.strip()]


def _clean(raw: dict) -> dict | None:
    """Garde uniquement les champs connus et les met au bon type ; None si le titre est invalide."""
    title = str(raw.get("title") or "").strip()
    if len(title) < 3:
        return None
    offer = {k: raw.get(k) for k in FIELDS if raw.get(k) not in (None, "")}
    offer["title"] = title[:200]
    for f in LIST_FIELDS:
        offer[f] = _split(raw.get(f))
    try:
        offer["experience_years"] = float(raw.get("experience_years") or 0)
    except ValueError:
        offer["experience_years"] = 0
    offer["description"] = str(raw.get("description") or "")
    return offer


def read_file(path: Path) -> list[dict]:
    if path.suffix.lower() == ".json":
        rows = json.loads(path.read_text(encoding="utf-8"))
    elif path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            sample = f.read(2048)
            f.seek(0)
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t") if sample else csv.excel
            rows = list(csv.DictReader(f, dialect=dialect))
    else:
        raise SystemExit("Format non supporté : utilisez un fichier .json ou .csv")
    return [o for r in rows if (o := _clean(r))]


def import_offers(offers: list[dict], publish: bool = True) -> tuple[int, int]:
    """Insère les offres ; renvoie (créées, ignorées comme doublons)."""
    init_db()
    db = SessionLocal()
    try:
        existing = {(normalize(t), normalize(loc)) for t, loc in db.execute(select(Offer.title, Offer.location))}
        created = skipped = 0
        for data in offers:
            key = (normalize(data["title"]), normalize(data.get("location")))
            if key in existing:
                skipped += 1
                continue
            existing.add(key)
            extra = {"status": "published", "published_at": utcnow()} if publish else {"status": "draft"}
            db.add(Offer(**data, **extra))
            created += 1
        db.commit()
        return created, skipped
    finally:
        db.close()


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    path = Path(args[0])
    if not path.exists():
        raise SystemExit(f"Fichier introuvable : {path}")
    offers = read_file(path)
    created, skipped = import_offers(offers, publish="--draft" not in sys.argv)
    print(f"{len(offers)} offres lues : {created} créées, {skipped} doublons ignorés.")


if __name__ == "__main__":
    main()
