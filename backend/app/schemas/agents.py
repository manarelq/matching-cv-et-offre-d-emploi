"""Schémas Pydantic des échanges JSON entre agents (validés avant chaque passage)."""
from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore")


class JobRequirements(_Base):
    degree_required: str | None = None
    degree_level: int = Field(0, ge=0, le=5)
    min_experience_years: float = Field(0, ge=0)
    required_skills: list[str] = []
    desired_skills: list[str] = []
    languages: list[str] = []
    other_requirements: str | None = None


class CandidateProfile(_Base):
    candidate_name: str | None = None
    education: list[str] = []
    education_level: int = Field(0, ge=0, le=5)
    experience_years: float = Field(0, ge=0)
    skills: list[str] = []
    languages: list[str] = []
    certifications: list[str] = []


class Inconsistency(_Base):
    type: str
    severity: str  # faible | moyenne | élevée
    message: str


class DiplomaInfo(_Base):
    title: str | None = None
    level: int = Field(0, ge=0, le=5)
    institution: str | None = None
    year: str | None = None
    holder_name: str | None = None


class CinInfo(_Base):
    holder_name: str | None = None
    cin_number_masked: str | None = None
    valid_format: bool = False


class DocumentVerificationResult(_Base):
    diploma: DiplomaInfo
    cin: CinInfo
    inconsistencies: list[Inconsistency] = []
    conformity_score: int = Field(100, ge=0, le=100)
    conformity_level: str = "conforme"  # conforme | à vérifier | non conforme


class MatchingResult(_Base):
    global_score: float = Field(ge=0, le=100)
    breakdown: dict[str, dict]
    matched_required_skills: list[str] = []
    missing_required_skills: list[str] = []
    matched_desired_skills: list[str] = []
    missing_desired_skills: list[str] = []
    matched_languages: list[str] = []
    missing_languages: list[str] = []
    experience: dict


class ReportResult(_Base):
    summary: str
    strengths: list[str] = []
    gaps: list[str] = []
    inconsistencies: list[str] = []
    conclusion: str
    recommendation: str
    markdown: str
