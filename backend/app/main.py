"""Point d'entrée FastAPI : uvicorn app.main:app --reload"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api import admin, applications, auth, interviews, notifications, offers
from app.config import settings
from app.database import SessionLocal, init_db
from app.models import User
from app.security import hash_password
from app.services.file_storage import upload_root
from app.services.processing import recover_interrupted

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("app")


def ensure_admin() -> None:
    """Crée le compte administrateur à partir des variables d'environnement s'il n'existe pas."""
    db = SessionLocal()
    try:
        email = settings.admin_email.strip().lower()
        if not db.scalar(select(User).where(User.email == email)):
            db.add(User(first_name=settings.admin_first_name, last_name=settings.admin_last_name, email=email,
                        password_hash=hash_password(settings.admin_password), role="admin"))
            db.commit()
            log.info("Compte administrateur créé : %s", email)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    upload_root()
    ensure_admin()
    if (n := recover_interrupted()):
        log.warning("%d candidature(s) interrompue(s) passée(s) en erreur.", n)
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Plateforme de recrutement basée sur l'Agentic AI : matching CV ↔ offre d'emploi.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

for router in (auth.router, offers.router, applications.router, interviews.router, notifications.router, admin.router):
    app.include_router(router)


@app.get("/health", tags=["Santé"])
def health():
    return {"status": "ok"}
