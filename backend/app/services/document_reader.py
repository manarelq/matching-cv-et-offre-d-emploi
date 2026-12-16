"""Lecture du texte des documents importés (PDF, DOCX, images via OCR optionnel)."""
from __future__ import annotations

from pathlib import Path

MIN_TEXT_CHARS = 15


class DocumentReadError(Exception):
    """Document illisible : le message est affichable à l'administrateur."""


def _ocr_enabled() -> bool:
    from app.config import settings

    return settings.ocr_enabled


def _ocr_image(image) -> str:
    try:
        import pytesseract
    except ImportError as exc:  # pragma: no cover
        raise DocumentReadError("OCR indisponible : installez pytesseract et Tesseract.") from exc
    return pytesseract.image_to_string(image, lang="fra+eng")


def _read_pdf(path: Path) -> str:
    import pdfplumber

    pages_text: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages_text.append(page.extract_text() or "")
        text = "\n".join(pages_text).strip()
        if len(text) < MIN_TEXT_CHARS and _ocr_enabled():
            text = "\n".join(_ocr_image(p.to_image(resolution=200).original) for p in pdf.pages)
    return text


def _read_docx(path: Path) -> str:
    from docx import Document

    doc = Document(str(path))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def _read_image(path: Path) -> str:
    if not _ocr_enabled():
        raise DocumentReadError(
            f"« {path.name} » est une image : activez l'OCR (OCR_ENABLED=true) pour la lire."
        )
    from PIL import Image

    return _ocr_image(Image.open(path))


def read_document(path: str | Path, display_name: str | None = None) -> str:
    """Retourne le texte du document ou lève DocumentReadError."""
    path = Path(path)
    name = display_name or path.name
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            text = _read_pdf(path)
        elif ext == ".docx":
            text = _read_docx(path)
        elif ext in {".png", ".jpg", ".jpeg"}:
            text = _read_image(path)
        elif ext == ".txt":
            text = path.read_text(encoding="utf-8", errors="ignore")
        else:
            raise DocumentReadError(f"Format non pris en charge : {name}")
    except DocumentReadError:
        raise
    except Exception as exc:
        raise DocumentReadError(f"Fichier illisible ou corrompu : {name}") from exc

    if len(text.strip()) < MIN_TEXT_CHARS:
        raise DocumentReadError(
            f"Aucun texte exploitable dans « {name} » (document scanné ? l'OCR est peut-être requis)."
        )
    return text
