"""Agent 2 – CV Extraction : CV (PDF/DOCX) -> profil structuré."""
import time

from app.agents.base import ANTI_BIAS_RULE, llm_validated, trace_entry
from app.schemas.agents import CandidateProfile
from app.services import heuristics, llm

NAME = "CV Extraction Agent"

SYSTEM = (
    "Tu es un assistant RH. Extrais du CV fourni un JSON avec les clés : candidate_name, education "
    "(liste d'intitulés de formation/diplômes), experience_years (nombre d'années d'expérience "
    "professionnelle cumulées), skills (liste), languages (liste), certifications (liste). " + ANTI_BIAS_RULE
)


def run(state: dict) -> dict:
    t0 = time.perf_counter()
    cv_text = state["cv_text"]
    data = CandidateProfile.model_validate(heuristics.extract_profile(cv_text)).model_dump()
    source = "heuristic"

    extra, warning = llm_validated(SYSTEM, cv_text[:12000], CandidateProfile)
    if extra:
        source = llm.provider_name()
        data = extra
        # le niveau de diplôme est calculé de façon déterministe à partir des intitulés
        levels = heuristics.detect_levels(" ".join(data["education"]))
        data["education_level"] = max(levels) if levels else heuristics.extract_degree_level(cv_text)

    return {"profile": {**data, "source": source}, "trace": [trace_entry(NAME, t0, source, warning)]}
