"""Validation (extension, taille, contenu réel) et stockage des documents importés."""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.config import settings

ALLOWED_EXTENSIONS = {
    "cv": {".pdf", ".docx"},
    "diploma": {".pdf", ".docx", ".png", ".jpg", ".jpeg"},
    "cin": {".pdf", ".docx", ".png", ".jpg", ".jpeg"},
}
DOC_LABELS = {"cv": "CV", "diploma": "diplôme", "cin": "CIN"}

# Signatures (« magic bytes ») : on ne se fie pas à l'extension seule.
_MAGIC = {
    ".pdf": (b"%PDF",),
    ".docx": (b"PK\x03\x04",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
}


def upload_root() -> Path:
    root = Path(settings.upload_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


async def save_document(file: UploadFile, doc_type: str, application_id: int) -> tuple[str, str]:
    """Valide puis enregistre le fichier. Retourne (chemin relatif, nom d'origine)."""
    label = DOC_LABELS[doc_type]
    name = Path(file.filename or "").name
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS[doc_type]:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS[doc_type]))
        raise HTTPException(422, f"Format non accepté pour le {label} ({ext or 'inconnu'}). Formats : {allowed}.")

    limit = settings.max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"Le {label} dépasse {settings.max_upload_mb} Mo.")
    if not data:
        raise HTTPException(422, f"Le fichier {label} est vide.")
    if not data.startswith(_MAGIC[ext]):
        raise HTTPException(422, f"Le contenu du fichier {label} ne correspond pas à son extension ({ext}).")

    folder = upload_root() / str(application_id)
    folder.mkdir(parents=True, exist_ok=True)
    stored = f"{doc_type}_{uuid.uuid4().hex}{ext}"
    (folder / stored).write_bytes(data)
    return f"{application_id}/{stored}", name


def absolute_path(relative: str) -> Path:
    path = (upload_root() / relative).resolve()
    if upload_root() not in path.parents:  # protection contre les chemins « ../ »
        raise HTTPException(400, "Chemin de fichier invalide.")
    return path


def delete_application_files(application_id: int) -> None:
    shutil.rmtree(upload_root() / str(application_id), ignore_errors=True)
