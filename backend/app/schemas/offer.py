from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OfferIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = ""
    degree_required: str | None = None
    experience_years: float = Field(0, ge=0, le=50)
    required_skills: list[str] = []
    desired_skills: list[str] = []
    languages: list[str] = []
    other_requirements: str | None = None
    location: str | None = None


class OfferUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    degree_required: str | None = None
    experience_years: float | None = Field(default=None, ge=0, le=50)
    required_skills: list[str] | None = None
    desired_skills: list[str] | None = None
    languages: list[str] | None = None
    other_requirements: str | None = None
    location: str | None = None


class OfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    degree_required: str | None
    experience_years: float
    required_skills: list[str]
    desired_skills: list[str]
    languages: list[str]
    other_requirements: str | None
    location: str | None
    status: str
    created_at: datetime
    published_at: datetime | None = None
    closed_at: datetime | None = None


class OfferSuggestion(BaseModel):
    """Version allégée d'une offre pour l'auto-complétion de la barre de recherche."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    location: str | None = None
    experience_years: float = 0
    required_skills: list[str] = []
