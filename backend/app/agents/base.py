"""Briques communes aux agents : appel LLM validé + trace d'exécution."""
from __future__ import annotations

import logging
import time
from typing import TypedDict
from typing import Annotated
import operator

from pydantic import BaseModel, ValidationError

from app.services import llm

log = logging.getLogger(__name__)

ANTI_BIAS_RULE = (
    "Ne relève JAMAIS le genre, l'âge, la nationalité, la situation familiale, la photo ni aucune "
    "caractéristique personnelle non pertinente pour le poste. Réponds uniquement en JSON valide, "
    "sans texte autour. Si une information est absente, laisse la valeur vide : n'invente rien."
)


class WorkflowState(TypedDict, total=False):
    # entrées
    offer: dict
    cv_text: str
    diploma_text: str
    cin_text: str
    # sorties des agents
    requirements: dict
    profile: dict
    verification: dict
    matching: dict
    report: dict
    # trace (fusionnée entre branches parallèles)
    trace: Annotated[list, operator.add]


def clean(d: dict) -> dict:
    """Retire les None renvoyés par un LLM pour laisser jouer les valeurs par défaut."""
    return {k: v for k, v in d.items() if v is not None}


def llm_validated(system: str, prompt: str, model: type[BaseModel]) -> tuple[dict | None, str | None]:
    """Retourne (données validées, avertissement). Données = None si LLM absent ou en échec."""
    if not llm.is_enabled():
        return None, None
    try:
        raw = llm.complete_json(system, prompt)
        return model.model_validate(clean(raw)).model_dump(), None
    except (llm.LLMError, ValidationError) as exc:
        log.warning("LLM indisponible ou réponse invalide, repli heuristique : %s", exc)
        return None, f"Repli heuristique : {str(exc)[:160]}"


def trace_entry(agent: str, started: float, source: str, warning: str | None = None) -> dict:
    entry = {"agent": agent, "source": source, "duration_ms": int((time.perf_counter() - started) * 1000)}
    if warning:
        entry["warning"] = warning
    return entry
