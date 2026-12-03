"""Calcul du score de matching (déterministe, donc explicable).

Score global = somme pondérée de 6 sous-scores (0-100). Pondérations issues de la
fiche technique ; elles sont modifiables ici (et à documenter dans le rapport).
"""
from __future__ import annotations

from app.services.heuristics import LEVEL_LABELS, canonical_language, canonical_skill

WEIGHTS = {
    "required_skills": 0.40,
    "experience": 0.20,
    "degree": 0.15,
    "desired_skills": 0.10,
    "languages": 0.05,
    "document_consistency": 0.10,
}

CRITERIA_LABELS = {
    "required_skills": "Compétences obligatoires",
    "experience": "Expérience",
    "degree": "Diplôme / formation",
    "desired_skills": "Compétences souhaitées",
    "languages": "Langues",
    "document_consistency": "Cohérence des documents",
}


def _match(wanted: list[str], available: list[str], canon) -> tuple[list[str], list[str]]:
    avail_keys = {canon(a) for a in available}
    matched, missing = [], []
    for w in wanted:
        (matched if canon(w) in avail_keys else missing).append(w)
    return matched, missing


def _ratio_score(matched: list[str], wanted: list[str]) -> float:
    return 100.0 if not wanted else round(100.0 * len(matched) / len(wanted), 1)


def degree_subscore(required_level: int, candidate_level: int) -> float:
    if required_level == 0:
        return 100.0
    if candidate_level >= required_level and candidate_level > 0:
        return 100.0
    if candidate_level == required_level - 1 and candidate_level > 0:
        return 60.0
    return 20.0 if candidate_level > 0 else 0.0


def experience_subscore(required: float, actual: float) -> float:
    if required <= 0:
        return 100.0
    return round(min(actual / required, 1.0) * 100, 1)


def compute_score(requirements: dict, profile: dict, verification: dict) -> dict:
    """Retourne le score global, le détail par critère et les listes de compétences.

    Seules des données professionnelles sont utilisées (aucune donnée personnelle
    comme l'âge, le genre ou la photo n'entre dans le calcul).
    """
    cand_skills = profile.get("skills", [])
    req_m, req_x = _match(requirements.get("required_skills", []), cand_skills, canonical_skill)
    des_m, des_x = _match(requirements.get("desired_skills", []), cand_skills, canonical_skill)
    lang_m, lang_x = _match(requirements.get("languages", []), profile.get("languages", []), canonical_language)

    req_exp = float(requirements.get("min_experience_years") or 0)
    act_exp = float(profile.get("experience_years") or 0)

    diploma_level = (verification.get("diploma") or {}).get("level", 0)
    cand_level = diploma_level or profile.get("education_level", 0)
    req_level = int(requirements.get("degree_level") or 0)

    sub = {
        "required_skills": _ratio_score(req_m, requirements.get("required_skills", [])),
        "experience": experience_subscore(req_exp, act_exp),
        "degree": degree_subscore(req_level, cand_level),
        "desired_skills": _ratio_score(des_m, requirements.get("desired_skills", [])),
        "languages": _ratio_score(lang_m, requirements.get("languages", [])),
        "document_consistency": float(verification.get("conformity_score", 0)),
    }

    details = {
        "required_skills": f"{len(req_m)}/{len(req_m) + len(req_x)} compétences obligatoires trouvées"
        if req_m or req_x else "Aucune compétence obligatoire demandée",
        "experience": f"{act_exp:g} an(s) constaté(s) pour {req_exp:g} an(s) demandé(s)"
        if req_exp else "Aucune expérience minimale demandée",
        "degree": f"Niveau constaté : {LEVEL_LABELS.get(cand_level, '?')} ; niveau demandé : {LEVEL_LABELS.get(req_level, '?')}",
        "desired_skills": f"{len(des_m)}/{len(des_m) + len(des_x)} compétences souhaitées trouvées"
        if des_m or des_x else "Aucune compétence souhaitée indiquée",
        "languages": f"{len(lang_m)}/{len(lang_m) + len(lang_x)} langues demandées trouvées"
        if lang_m or lang_x else "Aucune langue demandée",
        "document_consistency": f"Conformité des documents : {verification.get('conformity_level', 'inconnue')}",
    }

    breakdown = {
        key: {
            "label": CRITERIA_LABELS[key],
            "sub_score": sub[key],
            "weight": WEIGHTS[key],
            "contribution": round(sub[key] * WEIGHTS[key], 2),
            "details": details[key],
        }
        for key in WEIGHTS
    }
    global_score = round(sum(sub[k] * WEIGHTS[k] for k in WEIGHTS), 1)

    return {
        "global_score": global_score,
        "breakdown": breakdown,
        "matched_required_skills": req_m,
        "missing_required_skills": req_x,
        "matched_desired_skills": des_m,
        "missing_desired_skills": des_x,
        "matched_languages": lang_m,
        "missing_languages": lang_x,
        "experience": {"required": req_exp, "actual": act_exp, "gap": round(max(0.0, req_exp - act_exp), 1)},
    }
