from datetime import date, datetime

from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: int
    type: str
    original_name: str


class CandidateApplicationOut(BaseModel):
    id: int
    offer_id: int
    offer_title: str
    status: str
    status_label: str
    created_at: datetime
    error_message: str | None = None
    global_score: float | None = None  # visible une fois l'analyse terminée
    decision: str | None = None  # accepted | rejected
    interview_token: str | None = None  # seulement si accepté : sert au lien de choix de la date
    interview_date: date | None = None
    message: str | None = None
    modified_at: datetime | None = None
    can_edit: bool = False  # modifiable tant qu'aucune décision n'est prise et qu'aucune analyse n'est en cours


class CandidateResultOut(BaseModel):
    """Ce que voit le candidat : pas de rapport complet ni d'incohérences détaillées."""
    application_id: int
    offer_title: str
    status: str
    status_label: str
    global_score: float | None = None
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    documents_conformity: str | None = None  # message général, sans détail
    note: str = "Ce résultat est une aide à la décision ; la décision finale appartient au recruteur."


class PersonRef(BaseModel):
    id: int
    name: str
    email: str


class OfferRef(BaseModel):
    id: int
    title: str


class AdminApplicationOut(BaseModel):
    id: int
    candidate: PersonRef
    offer: OfferRef
    status: str
    status_label: str
    created_at: datetime
    processed_at: datetime | None = None
    error_message: str | None = None
    global_score: float | None = None
    conformity_level: str | None = None
    documents: list[DocumentOut] = []
    message: str | None = None
    decision: str | None = None
    decided_at: datetime | None = None
    interview_date: date | None = None
    modified_at: datetime | None = None


class ProcessRequest(BaseModel):
    application_ids: list[int]
