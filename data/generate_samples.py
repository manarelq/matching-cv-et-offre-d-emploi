"""Génère les documents FICTIFS de test (CV .docx, diplôme et CIN .pdf).

Usage :  python data/generate_samples.py
Dépendances : python-docx, reportlab.
Toutes les identités, numéros de CIN et diplômes sont inventés.
"""
import json
from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = Path(__file__).parent
SAMPLES = ROOT / "samples"

CANDIDATES = [
    {
        "key": "salma_alaoui", "offer_index": 0, "email": "salma.alaoui@example.test",
        "first": "Salma", "last": "Alaoui", "phone": "0600000001",
        "scenario": "Test 1 - profil fortement adéquat",
        "cv": {
            "summary": "Data Analyst avec 3 ans d'expérience en analyse et visualisation de données.",
            "experience": ["Data Analyst – Société Exemple A (2021 - 2024)", "Construction de tableaux de bord Power BI, requêtes SQL, scripts Python (Pandas)."],
            "education": ["Master en informatique décisionnelle – Université Fictive de Casablanca (2021)", "Licence en mathématiques appliquées (2019)"],
            "skills": "Python, SQL, Power BI, Pandas, Machine Learning, Git, Tableau, Statistiques",
            "languages": "Français (courant), Anglais (professionnel)",
            "certifications": ["Certification fictive Power BI Data Analyst"],
        },
        "diploma": {"title": "DIPLÔME DE MASTER EN INFORMATIQUE DÉCISIONNELLE", "first": "Salma", "last": "Alaoui", "inst": "Université Fictive de Casablanca", "year": "2021"},
        "cin": {"first": "Salma", "last": "Alaoui", "number": "AB123456"},
    },
    {
        "key": "youssef_tazi", "offer_index": 0, "email": "youssef.tazi@example.test",
        "first": "Youssef", "last": "Tazi", "phone": "0600000002",
        "scenario": "Tests 2 et 3 - compétences manquantes et expérience insuffisante",
        "cv": {
            "summary": "Jeune diplômé en gestion avec une première expérience en reporting.",
            "experience": ["Assistant reporting – Société Exemple B (2024 - 2025)", "Mise à jour de rapports Excel et requêtes SQL simples."],
            "education": ["Licence en gestion et statistiques – Université Fictive de Rabat (2024)"],
            "skills": "Excel, SQL, Statistiques",
            "languages": "Français, Anglais (notions)",
            "certifications": [],
        },
        "diploma": {"title": "DIPLÔME DE LICENCE EN GESTION ET STATISTIQUES", "first": "Youssef", "last": "Tazi", "inst": "Université Fictive de Rabat", "year": "2024"},
        "cin": {"first": "Youssef", "last": "Tazi", "number": "BK234567"},
    },
    {
        "key": "imane_bennani", "offer_index": 1, "email": "imane.bennani@example.test",
        "first": "Imane", "last": "Bennani", "phone": "0600000003",
        "scenario": "Test 1 - profil fortement adéquat (full stack)",
        "cv": {
            "summary": "Ingénieure logiciel full stack, 4 ans d'expérience en développement web.",
            "experience": ["Développeuse Full Stack – Société Exemple C (2022 - 2026)", "API Python, interfaces React, bases PostgreSQL, déploiement Docker, CI/CD."],
            "education": ["Diplôme d'ingénieur en génie logiciel – École Fictive d'Ingénieurs (2022)"],
            "skills": "JavaScript, TypeScript, React, Python, SQL, PostgreSQL, Docker, Git, REST API",
            "languages": "Français, Anglais, Arabe",
            "certifications": [],
        },
        "diploma": {"title": "DIPLÔME D'INGÉNIEUR D'ÉTAT EN GÉNIE LOGICIEL", "first": "Imane", "last": "Bennani", "inst": "École Fictive d'Ingénieurs", "year": "2022"},
        "cin": {"first": "Imane", "last": "Bennani", "number": "CD345678"},
    },
    {
        "key": "karim_idrissi", "offer_index": 1, "email": "karim.idrissi@example.test",
        "first": "Karim", "last": "El Idrissi", "phone": "0600000004",
        "scenario": "Test 4 - incohérences volontaires (niveau de diplôme + nom sur la CIN)",
        "cv": {
            "summary": "Développeur web, 3 ans d'expérience.",
            "experience": ["Développeur web – Société Exemple D (2023 - 2026)", "Applications JavaScript et React, API Python, requêtes SQL."],
            "education": ["Master en informatique – Université Fictive de Fès (2022)"],
            "skills": "JavaScript, React, Python, SQL, Git",
            "languages": "Français, Anglais",
            "certifications": [],
        },
        # Incohérences : le diplôme est une Licence en gestion, et la CIN porte un autre nom.
        "diploma": {"title": "DIPLÔME DE LICENCE EN GESTION", "first": "Karim", "last": "El Idrissi", "inst": "Université Fictive de Fès", "year": "2022"},
        "cin": {"first": "Karim", "last": "Ouazzani", "number": "EF456789"},
    },
    {
        "key": "nadia_chraibi", "offer_index": 0, "email": "nadia.chraibi@example.test",
        "first": "Nadia", "last": "Chraibi", "phone": "0600000005",
        "scenario": "Test 5 - document illisible (diplôme sans couche texte) -> erreur contrôlée",
        "cv": {
            "summary": "Analyste de données, 2 ans d'expérience.",
            "experience": ["Analyste de données – Société Exemple E (2024 - 2026)", "Analyses Python et SQL, rapports Power BI."],
            "education": ["Licence en informatique – Université Fictive de Marrakech (2023)"],
            "skills": "Python, SQL, Power BI, Git",
            "languages": "Français, Anglais",
            "certifications": [],
        },
        "diploma": None,  # PDF « scanné » volontairement vide de texte
        "cin": {"first": "Nadia", "last": "Chraibi", "number": "GH567890"},
    },
]


def make_cv(path: Path, c: dict, cv: dict) -> None:
    d = Document()
    d.add_heading(f"{c['first']} {c['last']}", level=0)
    d.add_paragraph(f"{c['email']} | {c['phone']}")
    d.add_paragraph(cv["summary"])
    d.add_heading("EXPÉRIENCE PROFESSIONNELLE", level=1)
    for line in cv["experience"]:
        d.add_paragraph(line)
    d.add_heading("FORMATION", level=1)
    for line in cv["education"]:
        d.add_paragraph(line)
    d.add_heading("COMPÉTENCES", level=1)
    d.add_paragraph(cv["skills"])
    d.add_heading("LANGUES", level=1)
    d.add_paragraph(cv["languages"])
    if cv["certifications"]:
        d.add_heading("CERTIFICATIONS", level=1)
        for line in cv["certifications"]:
            d.add_paragraph(line)
    d.save(path)


def make_pdf(path: Path, lines: list[str] | None) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    if lines is None:  # page « scannée » : uniquement des formes, aucun texte
        c.rect(60, 500, 470, 250)
        c.line(60, 500, 530, 750)
    else:
        y = 780
        for line in lines:
            c.setFont("Helvetica", 12)
            c.drawString(60, y, line)
            y -= 24
    c.save()


def main() -> None:
    meta = []
    for c in CANDIDATES:
        folder = SAMPLES / c["key"]
        folder.mkdir(parents=True, exist_ok=True)
        make_cv(folder / "cv.docx", c, c["cv"])
        dp = c["diploma"]
        make_pdf(folder / "diplome.pdf", None if dp is None else [
            "DOCUMENT FICTIF - TEST", dp["title"], f"Nom : {dp['last']}", f"Prénom : {dp['first']}",
            f"Établissement : {dp['inst']}", f"Année d'obtention : {dp['year']}"])
        make_pdf(folder / "cin.pdf", [
            "DOCUMENT FICTIF - TEST", "CARTE NATIONALE D'IDENTITE (EXEMPLE)",
            f"Nom : {c['cin']['last']}", f"Prénom : {c['cin']['first']}", f"N° CIN : {c['cin']['number']}"])
        meta.append({k: c[k] for k in ("key", "offer_index", "email", "first", "last", "phone", "scenario")})
    (ROOT / "candidates.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(meta)} candidats générés dans {SAMPLES}")


if __name__ == "__main__":
    main()
