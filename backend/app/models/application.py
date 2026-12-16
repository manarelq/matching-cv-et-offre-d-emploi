from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import utcnow


class ApplicationStatus:
    SUBMITTED = "submitted"  # Candidature envoyée (transitoire)
    PENDING = "pending"  # En attente de traitement
    PROCESSING = "processing"  # En cours de traitement
    DONE = "done"  # Analyse terminée
    ERROR = "error"  # Erreur de traitement


STATUS_LABELS = {
    ApplicationStatus.SUBMITTED: "Candidature envoyée",
    ApplicationStatus.PENDING: "En attente de traitement",
    ApplicationStatus.PROCESSING: "En cours de traitement",
    ApplicationStatus.DONE: "Analyse terminée",
    ApplicationStatus.ERROR: "Erreur de traitement",
}

DECISION_ACCEPTED = "accepted"
DECISION_REJECTED = "rejected"

DOCUMENT_TYPES = ("cv", "diploma", "cin")


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("candidate_id", "offer_id", name="uq_candidate_offer"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default=ApplicationStatus.PENDING, index=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    modified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # dernière modif. par le candidat

    # Décision du recruteur et entretien
    decision: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)  # accepted | rejected
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    interview_token: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    interview_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    interview_booked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    candidate = relationship("User", back_populates="applications")
    offer = relationship("Offer", back_populates="applications")
    documents = relationship("Document", back_populates="application", cascade="all, delete-orphan")
    profile = relationship("ExtractedProfile", uselist=False, cascade="all, delete-orphan")
    verification = relationship("DocumentVerification", uselist=False, cascade="all, delete-orphan")
    result = relationship("AnalysisResult", uselist=False, cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), index=True)
    type: Mapped[str] = mapped_column(String(20))  # cv | diploma | cin
    file_path: Mapped[str] = mapped_column(String(500))
    original_name: Mapped[str] = mapped_column(String(255))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    application = relationship("Application", back_populates="documents")


class StructuredRequirements(Base):
    """Sortie de l'agent 1 (Job Requirement)."""

    __tablename__ = "structured_requirements"

    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id"), primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    offer = relationship("Offer", back_populates="structured")


class ExtractedProfile(Base):
    """Sortie de l'agent 2 (CV Extraction)."""

    __tablename__ = "extracted_profiles"

    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class DocumentVerification(Base):
    """Sortie de l'agent 3 (Document Verification)."""

    __tablename__ = "document_verifications"

    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class AnalysisResult(Base):
    """Sorties des agents 4 (Matching) et 5 (Report)."""

    __tablename__ = "analysis_results"

    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), primary_key=True)
    global_score: Mapped[float] = mapped_column(Float)
    breakdown: Mapped[dict] = mapped_column(JSON)
    matched_skills: Mapped[list] = mapped_column(JSON, default=list)
    missing_skills: Mapped[list] = mapped_column(JSON, default=list)
    report: Mapped[dict] = mapped_column(JSON)
    trace: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
