"""Agent 5 – Report : rédige un rapport explicable à partir des sorties 1 à 4."""
import json
import time

from pydantic import BaseModel

from app.agents.base import ANTI_BIAS_RULE, llm_validated, trace_entry
from app.schemas.agents import ReportResult
from app.services import llm

NAME = "Report Agent"

SYSTEM = (
    "Tu rédiges, en français, la synthèse d'un rapport de matching CV/offre à partir de faits déjà "
    "calculés. N'ajoute aucun fait nouveau. Réponds en JSON : {\"summary\": \"2-3 phrases\", "
    "\"conclusion\": \"2-3 phrases rappelant que la décision finale appartient au recruteur\"}. " + ANTI_BIAS_RULE
)


class _Narrative(BaseModel):
    summary: str
    conclusion: str


def recommendation_for(score: float, conformity: str = "conforme") -> str:
    if score >= 75:
        if conformity != "conforme":
            return "Profil adéquat sous réserve de vérification des documents"
        return "Profil fortement adéquat"
    if score >= 55:
        return "Profil partiellement adéquat"
    return "Profil peu adéquat"


def build_report(state: dict) -> dict:
    req, prof, ver, match = state["requirements"], state["profile"], state["verification"], state["matching"]
    offer_title = state["offer"].get("title", "le poste")
    score = match["global_score"]
    name = prof.get("candidate_name") or "Le candidat"
    exp = match["experience"]

    strengths, gaps = [], []
    if match["matched_required_skills"]:
        strengths.append("Compétences obligatoires présentes : " + ", ".join(match["matched_required_skills"]) + ".")
    if match["matched_desired_skills"]:
        strengths.append("Compétences souhaitées présentes : " + ", ".join(match["matched_desired_skills"]) + ".")
    if exp["required"] and exp["gap"] == 0:
        strengths.append(f"Expérience suffisante ({exp['actual']:g} an(s) pour {exp['required']:g} demandé(s)).")
    if match["breakdown"]["degree"]["sub_score"] == 100 and req.get("degree_level"):
        strengths.append("Niveau de formation conforme à l'exigence.")
    if match["matched_languages"]:
        strengths.append("Langues demandées maîtrisées : " + ", ".join(match["matched_languages"]) + ".")
    if ver["conformity_level"] == "conforme":
        strengths.append("Documents (CV, diplôme, CIN) cohérents entre eux.")

    if match["missing_required_skills"]:
        gaps.append("Compétences obligatoires non identifiées : " + ", ".join(match["missing_required_skills"]) + ".")
    if match["missing_desired_skills"]:
        gaps.append("Compétences souhaitées non identifiées : " + ", ".join(match["missing_desired_skills"]) + ".")
    if exp["gap"] > 0:
        gaps.append(f"Expérience inférieure à l'exigence : écart de {exp['gap']:g} an(s).")
    if match["breakdown"]["degree"]["sub_score"] < 100:
        gaps.append("Niveau de formation inférieur à l'exigence ou non identifié.")
    if match["missing_languages"]:
        gaps.append("Langues non identifiées : " + ", ".join(match["missing_languages"]) + ".")

    issues = [f"[{i['severity']}] {i['message']}" for i in ver["inconsistencies"]]
    recommendation = recommendation_for(score, ver["conformity_level"])
    summary = (
        f"{name} obtient un score de {score:g}/100 pour « {offer_title} » ({recommendation.lower()}). "
        f"{len(match['matched_required_skills'])}/{len(match['matched_required_skills']) + len(match['missing_required_skills'])} "
        f"compétences obligatoires identifiées ; conformité des documents : {ver['conformity_level']}."
    )
    conclusion = (
        "Ce score est une aide à la décision calculée à partir d'extractions automatiques qui peuvent comporter "
        "des erreurs. "
        + ("Des incohérences entre documents doivent être vérifiées avant toute décision. " if issues else "")
        + "La décision finale de recrutement appartient au recruteur."
    )

    return {"summary": summary, "strengths": strengths, "gaps": gaps, "inconsistencies": issues,
            "conclusion": conclusion, "recommendation": recommendation}


def to_markdown(r: dict, match: dict) -> str:
    lines = [f"## {r['recommendation']} – {match['global_score']:g}/100", "", r["summary"], "", "### Points forts"]
    lines += [f"- {s}" for s in r["strengths"]] or ["- Aucun point fort identifié."]
    lines += ["", "### Manques"] + ([f"- {g}" for g in r["gaps"]] or ["- Aucun manque identifié."])
    lines += ["", "### Incohérences entre documents"] + ([f"- {i}" for i in r["inconsistencies"]] or ["- Aucune incohérence détectée."])
    lines += ["", "### Détail du score"]
    for c in match["breakdown"].values():
        lines.append(f"- {c['label']} : {c['sub_score']:g}/100 × {c['weight']:.0%} = {c['contribution']:g} pt ({c['details']})")
    lines += ["", "### Conclusion", r["conclusion"]]
    return "\n".join(lines)


def run(state: dict) -> dict:
    t0 = time.perf_counter()
    report = build_report(state)
    source, warning = "rules", None

    # Le LLM ne reformule que la synthèse et la conclusion, à partir de faits déjà calculés.
    facts = json.dumps({k: report[k] for k in ("summary", "strengths", "gaps", "inconsistencies")}, ensure_ascii=False)
    narrative, warning = llm_validated(SYSTEM, facts, _Narrative)
    if narrative:
        report.update(narrative)
        source = llm.provider_name()

    report["markdown"] = to_markdown(report, state["matching"])
    data = ReportResult.model_validate(report).model_dump()
    return {"report": {**data, "source": source}, "trace": [trace_entry(NAME, t0, source, warning)]}
