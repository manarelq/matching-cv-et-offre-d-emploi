"""Agent 1 – Job Requirement : exigences de l'offre -> JSON structuré."""
import json
import time

from app.agents.base import ANTI_BIAS_RULE, llm_validated, trace_entry
from app.schemas.agents import JobRequirements
from app.services import heuristics, llm

NAME = "Job Requirement Agent"

SYSTEM = (
    "Tu es un assistant RH. À partir d'une offre d'emploi, extrais ses exigences en JSON avec les clés : "
    "degree_required (texte), degree_level (0 non précisé, 1 bac, 2 bac+2, 3 licence, 4 master/ingénieur, "
    "5 doctorat ; le niveau MINIMUM accepté), min_experience_years (nombre), required_skills (liste), "
    "desired_skills (liste), languages (liste), other_requirements (texte). " + ANTI_BIAS_RULE
)


def run(state: dict) -> dict:
    t0 = time.perf_counter()
    offer = state["offer"]
    data = JobRequirements.model_validate(heuristics.structure_requirements(offer)).model_dump()
    source, warning = "heuristic", None

    # Les champs saisis par l'administrateur font foi ; le LLM ne complète que ce qui reste vide.
    extra, warning = llm_validated(SYSTEM, json.dumps(offer, ensure_ascii=False), JobRequirements)
    if extra:
        source = llm.provider_name()
        for key, value in data.items():
            if value in (None, "", [], 0, 0.0):
                data[key] = extra.get(key, value)

    return {"requirements": {**data, "source": source}, "trace": [trace_entry(NAME, t0, source, warning)]}
