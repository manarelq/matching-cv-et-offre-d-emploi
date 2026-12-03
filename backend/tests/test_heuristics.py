"""Tests des heuristiques, du score et de la lecture des documents (sans base ni LLM)."""
import json
from pathlib import Path

import pytest

from app.services import heuristics as h
from app.services.document_reader import DocumentReadError, read_document
from app.services.scoring import WEIGHTS, compute_score

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "data" / "samples"
OFFERS = json.loads((ROOT / "data" / "offers.json").read_text(encoding="utf-8"))


def analyse(key: str, offer_index: int) -> dict:
    cv = read_document(SAMPLES / key / "cv.docx")
    profile = h.extract_profile(cv)
    diploma = h.extract_diploma(read_document(SAMPLES / key / "diplome.pdf"))
    cin = h.extract_cin(read_document(SAMPLES / key / "cin.pdf"))
    verification = {"diploma": diploma, **h.compare_documents(profile, diploma, cin)}
    requirements = h.structure_requirements(OFFERS[offer_index])
    return {"profile": profile, "verification": verification, "score": compute_score(requirements, profile, verification)}


def test_weights_sum_to_one():
    assert abs(sum(WEIGHTS.values()) - 1) < 1e-9


def test_normalize_and_aliases():
    assert h.canonical_skill("PowerBI") == h.canonical_skill("Power BI")
    assert h.canonical_skill("Postgres") == h.canonical_skill("PostgreSQL")
    assert h.canonical_language("anglais (courant)") == h.canonical_language("English")


def test_degree_levels():
    assert h.extract_degree_level("Licence ou Master en informatique", mode="min") == 3
    assert h.extract_degree_level("Master en informatique ou diplôme d'ingénieur", mode="min") == 4
    assert h.extract_degree_level("Diplôme de Licence en gestion") == 3


def test_names_match():
    assert h.names_match("Karim El Idrissi", "Idrissi Karim") is True
    assert h.names_match("Karim El Idrissi", "Karim Ouazzani") is False
    assert h.names_match(None, "x y") is None


def test_formula_example_from_report():
    # Sous-scores 80/100/100/50/100/90 -> 86,0 (le rapport de conception indiquait 85,5 par erreur)
    sub = {"required_skills": 80, "experience": 100, "degree": 100, "desired_skills": 50, "languages": 100, "document_consistency": 90}
    assert round(sum(sub[k] * WEIGHTS[k] for k in WEIGHTS), 1) == 86.0


def test_strong_candidate():
    r = analyse("salma_alaoui", 0)
    assert r["profile"]["candidate_name"] == "Salma Alaoui"
    assert r["score"]["missing_required_skills"] == []
    assert r["verification"]["conformity_level"] == "conforme"
    assert r["score"]["global_score"] >= 90


def test_weak_candidate_missing_skills_and_experience_gap():
    r = analyse("youssef_tazi", 0)
    assert set(r["score"]["missing_required_skills"]) == {"Python", "Power BI"}
    assert r["score"]["experience"]["gap"] > 0
    assert r["score"]["global_score"] < 60


def test_full_stack_candidate():
    r = analyse("imane_bennani", 1)
    assert r["score"]["missing_required_skills"] == []
    assert r["score"]["global_score"] >= 90


def test_inconsistencies_detected():
    r = analyse("karim_idrissi", 1)
    types = {i["type"] for i in r["verification"]["inconsistencies"]}
    assert {"nom_cin", "niveau_diplome"} <= types
    assert r["verification"]["conformity_level"] != "conforme"


def test_unreadable_document_raises():
    with pytest.raises(DocumentReadError):
        read_document(SAMPLES / "nadia_chraibi" / "diplome.pdf")


def test_cin_is_masked():
    assert h.mask_cin("AB123456") == "AB****56"
