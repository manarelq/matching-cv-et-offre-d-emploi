"""Agent 4 – Matching : exigences + profil + vérification -> score explicable.

Volontairement déterministe (pas de LLM) : le même dossier donne toujours le même
score, et chaque point est justifiable.
"""
import time

from app.agents.base import trace_entry
from app.schemas.agents import MatchingResult
from app.services.scoring import compute_score

NAME = "Matching Agent"


def run(state: dict) -> dict:
    t0 = time.perf_counter()
    result = compute_score(state["requirements"], state["profile"], state["verification"])
    data = MatchingResult.model_validate(result).model_dump()
    return {"matching": data, "trace": [trace_entry(NAME, t0, "rules")]}
