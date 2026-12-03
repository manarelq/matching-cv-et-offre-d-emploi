"""Orchestrateur Agentic AI (LangGraph).

        ┌─> Agent 1 (Job Requirement) ──────────────┐
START ──┤                                           ├─> Agent 4 (Matching) ─> Agent 5 (Report) ─> END
        └─> Agent 2 (CV Extraction) ─> Agent 3 (Docs)┘

Les agents 1 et 2 s'exécutent en parallèle ; 3 dépend de 2 ; 4 attend 1 et 3 ;
5 dépend de 4. Si LangGraph n'est pas installé, un exécuteur séquentiel équivalent est utilisé.
"""
from __future__ import annotations

import logging
from functools import lru_cache

from app.agents import cv_extraction, document_verification, job_requirement, matching, report

log = logging.getLogger(__name__)

NODES = {
    "job_requirement": job_requirement.run,
    "cv_extraction": cv_extraction.run,
    "document_verification": document_verification.run,
    "matching": matching.run,
    "report": report.run,
}


@lru_cache
def _compiled_graph():
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError:
        return None
    from app.agents.base import WorkflowState

    g = StateGraph(WorkflowState)
    for name, fn in NODES.items():
        g.add_node(name, fn)
    g.add_edge(START, "job_requirement")
    g.add_edge(START, "cv_extraction")
    g.add_edge("cv_extraction", "document_verification")
    g.add_edge(["job_requirement", "document_verification"], "matching")
    g.add_edge("matching", "report")
    g.add_edge("report", END)
    return g.compile()


def _run_sequential(state: dict) -> dict:
    state = dict(state)
    state.setdefault("trace", [])
    for name in ("job_requirement", "cv_extraction", "document_verification", "matching", "report"):
        update = NODES[name](state)
        update_trace = update.pop("trace", [])
        state.update(update)
        state["trace"] = state["trace"] + update_trace
    return state


def run_workflow(offer: dict, cv_text: str, diploma_text: str, cin_text: str) -> dict:
    """Exécute les 5 agents et retourne l'état final (exigences, profil, vérification, score, rapport, trace)."""
    initial = {"offer": offer, "cv_text": cv_text, "diploma_text": diploma_text, "cin_text": cin_text, "trace": []}
    graph = _compiled_graph()
    if graph is None:
        log.info("LangGraph absent : exécution séquentielle.")
        return _run_sequential(initial)
    return graph.invoke(initial)
