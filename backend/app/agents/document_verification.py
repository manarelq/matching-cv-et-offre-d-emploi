"""Agent 3 – Document Verification : diplôme + CIN comparés au profil du CV."""
import time

from app.agents.base import ANTI_BIAS_RULE, llm_validated, trace_entry
from app.config import settings
from app.schemas.agents import CinInfo, DiplomaInfo, DocumentVerificationResult
from pydantic import BaseModel

from app.services import heuristics, llm

NAME = "Document Verification Agent"

SYSTEM = (
    "Tu lis un diplôme et une carte d'identité (documents fictifs de test). Réponds en JSON : "
    "{\"diploma\": {title, level (0-5), institution, year, holder_name}, \"cin\": {holder_name, cin_number}}. "
    + ANTI_BIAS_RULE
)


class _Extraction(BaseModel):
    diploma: dict = {}
    cin: dict = {}


def run(state: dict) -> dict:
    t0 = time.perf_counter()
    profile = state["profile"]
    diploma = heuristics.extract_diploma(state["diploma_text"])
    cin = heuristics.extract_cin(state["cin_text"])
    source, warning = "heuristic", None

    # Confidentialité : par défaut, ces documents ne quittent jamais le serveur.
    if settings.llm_send_identity_documents:
        prompt = f"DIPLÔME :\n{state['diploma_text'][:4000]}\n\nCARTE D'IDENTITÉ :\n{state['cin_text'][:2000]}"
        extra, warning = llm_validated(SYSTEM, prompt, _Extraction)
        if extra:
            source = llm.provider_name()
            for key, value in (extra["diploma"] or {}).items():
                if value and not diploma.get(key):
                    diploma[key] = value
            for key, value in (extra["cin"] or {}).items():
                if value and not cin.get(key):
                    cin[key] = value

    comparison = heuristics.compare_documents(profile, diploma, cin)
    result = DocumentVerificationResult(
        diploma=DiplomaInfo.model_validate({k: (str(v) if k == "year" and v else v) for k, v in diploma.items()}),
        cin=CinInfo(
            holder_name=cin.get("holder_name"),
            cin_number_masked=heuristics.mask_cin(cin.get("cin_number")),
            valid_format=bool(cin.get("cin_number")),
        ),
        **comparison,
    ).model_dump()
    return {"verification": {**result, "source": source}, "trace": [trace_entry(NAME, t0, source, warning)]}
