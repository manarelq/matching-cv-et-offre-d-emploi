"""Génère un jeu d'offres d'emploi FICTIVES mais réalistes : python data/generate_offers.py [N]

Sortie : data/offers_extra.json (même format que offers.json, 120 offres par défaut).
Le tirage est déterministe (graine fixe) : relancer le script donne le même fichier.
Les compétences et langues utilisent exactement le vocabulaire de heuristics.py, donc
l'analyse des candidatures (matching, scoring) fonctionne sur ces offres comme sur les 2 d'origine.
"""
import json
import random
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "offers_extra.json"

CITIES = ["Casablanca", "Rabat", "Marrakech", "Tanger", "Agadir", "Fès", "Meknès", "Oujda",
          "Kénitra", "Tétouan", "Salé", "El Jadida"]
CITY_WEIGHTS = [6, 4, 3, 3, 3, 2, 1, 1, 1, 1, 1, 1]

# (titre, mission, compétences requises possibles, compétences souhaitées possibles)
ROLES = [
    ("Data Analyst",
     "transformer les données métier en indicateurs de pilotage, construire des tableaux de bord et automatiser les analyses",
     ["Python", "SQL", "Power BI", "Excel", "Statistiques"], ["Tableau", "Machine Learning", "Git", "Pandas"]),
    ("Data Scientist",
     "concevoir, entraîner et évaluer des modèles prédictifs pour répondre à des enjeux métier concrets",
     ["Python", "Machine Learning", "Pandas", "Scikit-learn", "Statistiques", "SQL"], ["Deep Learning", "PyTorch", "Docker", "Git", "Spark"]),
    ("Data Engineer",
     "construire et maintenir les pipelines de données (collecte, transformation, stockage) fiables et industrialisés",
     ["Python", "SQL", "ETL", "Airflow", "PostgreSQL"], ["Spark", "Docker", "AWS", "Kubernetes", "Git"]),
    ("Ingénieur Machine Learning",
     "industrialiser des modèles de machine learning et assurer leur déploiement et leur suivi en production",
     ["Python", "Machine Learning", "Docker", "Scikit-learn", "Git"], ["TensorFlow", "PyTorch", "Kubernetes", "CI/CD", "AWS"]),
    ("Ingénieur IA Générative",
     "développer des applications basées sur des LLM (assistants, agents, recherche documentaire) avec une approche orientée produit",
     ["Python", "LangChain", "REST API", "FastAPI"], ["LangGraph", "Docker", "Redis", "Git", "PostgreSQL"]),
    ("Analyste Business Intelligence",
     "modéliser les données, concevoir des rapports décisionnels et accompagner les métiers dans leur utilisation",
     ["SQL", "Power BI", "Excel", "ETL"], ["Tableau", "Python", "Azure", "Statistiques"]),
    ("Développeur Full Stack",
     "concevoir et développer des applications web (API et interfaces) au sein d'une équipe agile, de la conception au déploiement",
     ["JavaScript", "React", "Node.js", "SQL", "REST API"], ["TypeScript", "Docker", "Git", "CI/CD", "MongoDB"]),
    ("Développeur Front-End",
     "développer des interfaces web performantes, accessibles et responsives en lien étroit avec l'équipe design",
     ["JavaScript", "React", "HTML", "CSS"], ["TypeScript", "Git", "Vue.js", "Agile"]),
    ("Développeur Front-End Angular",
     "faire évoluer une application métier Angular et garantir la qualité du code et des tests",
     ["Angular", "TypeScript", "HTML", "CSS"], ["Git", "REST API", "Agile", "CI/CD"]),
    ("Développeur Back-End Python",
     "développer des API robustes et maintenables et optimiser les performances des services existants",
     ["Python", "FastAPI", "PostgreSQL", "REST API"], ["Django", "Docker", "Redis", "Celery", "Git"]),
    ("Développeur Back-End Django",
     "développer et maintenir une plateforme web Django et ses intégrations avec les systèmes partenaires",
     ["Python", "Django", "PostgreSQL", "REST API"], ["Celery", "Redis", "Docker", "Git"]),
    ("Développeur Java / Spring Boot",
     "concevoir des micro-services Java et participer à l'architecture des solutions de la plateforme",
     ["Java", "Spring Boot", "SQL", "REST API"], ["Docker", "Kubernetes", "CI/CD", "MySQL", "Git"]),
    ("Développeur Node.js",
     "développer des services Node.js temps réel et des API consommées par les applications web et mobiles",
     ["Node.js", "JavaScript", "MongoDB", "REST API"], ["TypeScript", "Redis", "Docker", "Git"]),
    ("Développeur PHP",
     "maintenir et faire évoluer des applications web PHP et migrer progressivement les modules historiques",
     ["PHP", "MySQL", "HTML", "CSS", "JavaScript"], ["Git", "REST API", "Linux", "Vue.js"]),
    ("Développeur .NET",
     "développer des applications d'entreprise en C# et assurer leur évolution dans un contexte agile",
     ["C#", "SQL", "REST API", "Git"], ["Azure", "Agile", "CI/CD", "Docker"]),
    ("Ingénieur DevOps",
     "automatiser le déploiement, superviser les environnements et fiabiliser la chaîne CI/CD des équipes de développement",
     ["Docker", "CI/CD", "Linux", "Git", "Kubernetes"], ["AWS", "Azure", "Python", "Airflow"]),
    ("Ingénieur Cloud",
     "concevoir et exploiter des architectures cloud sécurisées, scalables et maîtrisées en coût",
     ["AWS", "Linux", "Docker", "CI/CD"], ["Kubernetes", "Azure", "Python", "Git"]),
    ("Administrateur de Bases de Données",
     "garantir la disponibilité, la performance et la sécurité des bases de données de production",
     ["SQL", "PostgreSQL", "MySQL", "Linux"], ["MongoDB", "Python", "Redis", "ETL"]),
    ("Ingénieur Big Data",
     "traiter de gros volumes de données et optimiser les traitements distribués de la plateforme data",
     ["Spark", "Python", "SQL", "Linux"], ["Airflow", "Kubernetes", "AWS", "ETL"]),
    ("Ingénieur QA Automatisation",
     "définir la stratégie de tests, automatiser les scénarios et intégrer la qualité dans la chaîne CI/CD",
     ["Python", "REST API", "Git", "CI/CD"], ["Docker", "JavaScript", "Agile", "SQL"]),
    ("Product Owner Data",
     "recueillir les besoins métier, prioriser le backlog et piloter la livraison de produits data avec les équipes techniques",
     ["Agile", "SQL", "Excel"], ["Power BI", "Python", "Statistiques", "Tableau"]),
]

# niveau -> (libellé, expérience min/max, diplômes possibles)
LEVELS = [
    ("Junior", (0, 1), ["Licence en informatique", "Master en informatique ou statistiques", "Diplôme d'ingénieur en informatique"]),
    ("", (2, 4), ["Master en informatique ou diplôme d'ingénieur", "Licence ou Master en informatique ou statistiques"]),
    ("Senior", (5, 8), ["Master en informatique ou diplôme d'ingénieur", "Diplôme d'ingénieur en informatique"]),
]
LEVEL_WEIGHTS = [3, 5, 2]

INTROS = [
    "Rejoignez une équipe en croissance",
    "Au sein d'une équipe technique dynamique",
    "Dans le cadre du développement de nos activités",
    "Pour accompagner la transformation digitale de nos clients",
    "Au cœur d'un projet stratégique",
]
OTHER_REQ = [
    "Esprit d'équipe et bonne communication écrite et orale.",
    "Autonomie, rigueur et sens de l'organisation.",
    "Capacité à communiquer des résultats à des non-spécialistes.",
    "Bonnes pratiques de test et de revue de code.",
    "Curiosité technique et goût pour la veille technologique.",
    "Capacité à travailler en mode projet avec des échéances serrées.",
    None,
]
LANGUAGE_SETS = [["Français", "Anglais"], ["Français", "Anglais"], ["Français", "Anglais"], ["Français"], ["Arabe", "Français", "Anglais"]]


def make_offer(rng: random.Random, role: tuple, level: tuple, city: str) -> dict:
    title, mission, req_pool, des_pool = role
    label, (exp_min, exp_max), degrees = level
    n_req = min(len(req_pool), rng.randint(3, 4))
    required = rng.sample(req_pool, n_req)
    desired = [s for s in rng.sample(des_pool, min(len(des_pool), rng.randint(2, 3))) if s not in required]
    full_title = f"{title} {label}".strip() if label else title
    experience = rng.randint(exp_min, exp_max)
    description = (
        f"{rng.choice(INTROS)}, vous aurez pour mission de {mission}. "
        f"Vous travaillerez avec {', '.join(required[:3])} et collaborerez avec les équipes produit et métier. "
        f"Poste basé à {city}."
    )
    return {
        "title": full_title,
        "description": description,
        "degree_required": rng.choice(degrees),
        "experience_years": experience,
        "required_skills": required,
        "desired_skills": desired,
        "languages": rng.choice(LANGUAGE_SETS),
        "other_requirements": rng.choice(OTHER_REQ),
        "location": city,
    }


def generate(n: int = 120, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    offers, seen = [], set()
    attempts = 0
    while len(offers) < n and attempts < n * 50:
        attempts += 1
        role = rng.choice(ROLES)
        level = rng.choices(LEVELS, weights=LEVEL_WEIGHTS)[0]
        city = rng.choices(CITIES, weights=CITY_WEIGHTS)[0]
        offer = make_offer(rng, role, level, city)
        key = (offer["title"], offer["location"])
        if key in seen:  # pas deux fois la même offre dans la même ville
            continue
        seen.add(key)
        offers.append(offer)
    return offers


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    data = generate(count)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(data)} offres écrites dans {OUT}")
