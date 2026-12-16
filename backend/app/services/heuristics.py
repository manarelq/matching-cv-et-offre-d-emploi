"""Extraction d'informations par règles (sans LLM).

Ce module est volontairement en Python pur (aucune dépendance) : il sert de
repli quand aucun LLM n'est configuré (LLM_PROVIDER=mock) ou quand un appel
LLM échoue, et il est facile à tester.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime

# --------------------------------------------------------------------------
# Normalisation
# --------------------------------------------------------------------------


def normalize(text: str) -> str:
    """Minuscules, sans accents, espaces compactés."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text.lower()).strip()


# --------------------------------------------------------------------------
# Vocabulaires
# --------------------------------------------------------------------------

SKILL_VOCAB: dict[str, list[str]] = {
    "Python": ["python"],
    "SQL": ["sql", "t-sql", "pl/sql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "MongoDB": ["mongodb", "mongo"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Excel": ["excel"],
    "Machine Learning": ["machine learning", "apprentissage automatique", "ml"],
    "Deep Learning": ["deep learning", "apprentissage profond"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Scikit-learn": ["scikit-learn", "sklearn"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "Git": ["git", "github", "gitlab"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript"],
    "React": ["react", "react.js", "reactjs"],
    "Node.js": ["node.js", "nodejs", "node"],
    "Angular": ["angular"],
    "Vue.js": ["vue.js", "vuejs", "vue"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "Flask": ["flask"],
    "Spring Boot": ["spring boot", "spring"],
    "Java": ["java"],
    "C#": ["c#"],
    "C++": ["c++"],
    "PHP": ["php"],
    "REST API": ["rest api", "api rest", "restful"],
    "CI/CD": ["ci/cd", "cicd"],
    "Linux": ["linux"],
    "AWS": ["aws"],
    "Azure": ["azure"],
    "Agile": ["agile", "scrum"],
    "Statistiques": ["statistiques", "statistics", "statistique"],
    "ETL": ["etl"],
    "Spark": ["spark", "pyspark"],
    "Airflow": ["airflow"],
    "LangChain": ["langchain"],
    "LangGraph": ["langgraph"],
    "Redis": ["redis"],
    "Celery": ["celery"],
}

LANGUAGE_VOCAB: dict[str, list[str]] = {
    "Français": ["francais", "french"],
    "Anglais": ["anglais", "english"],
    "Arabe": ["arabe", "arabic"],
    "Espagnol": ["espagnol", "spanish"],
    "Allemand": ["allemand", "german"],
    "Italien": ["italien", "italian"],
}

_SKILL_ALIAS: dict[str, str] = {}
for _display, _aliases in SKILL_VOCAB.items():
    _SKILL_ALIAS[normalize(_display)] = _display
    for _a in _aliases:
        _SKILL_ALIAS[normalize(_a)] = _display

_LANG_ALIAS: dict[str, str] = {}
for _display, _aliases in LANGUAGE_VOCAB.items():
    _LANG_ALIAS[normalize(_display)] = _display
    for _a in _aliases:
        _LANG_ALIAS[normalize(_a)] = _display


def canonical_skill(skill: str) -> str:
    """Clé de comparaison d'une compétence (gère alias et casse)."""
    n = normalize(skill)
    return normalize(_SKILL_ALIAS.get(n, n))


def canonical_language(lang: str) -> str:
    n = normalize(re.sub(r"\(.*?\)", "", lang))
    return normalize(_LANG_ALIAS.get(n, n))


def _term_in_text(term: str, norm_text: str) -> bool:
    pattern = r"(?<![a-z0-9+#])" + re.escape(term) + r"(?![a-z0-9+#])"
    return re.search(pattern, norm_text) is not None


# Mots courants du français : reconnus seulement dans la section « Compétences »
# (ou dans une liste explicite), pas dans le texte libre.
AMBIGUOUS_SKILLS = {"Tableau"}


def find_vocab_terms(text: str, vocab: dict[str, list[str]], skip: set[str] | frozenset = frozenset()) -> list[str]:
    norm = normalize(text)
    found = []
    for display, aliases in vocab.items():
        if display in skip:
            continue
        terms = {normalize(display), *[normalize(a) for a in aliases]}
        if any(_term_in_text(t, norm) for t in terms):
            found.append(display)
    return found


# --------------------------------------------------------------------------
# Niveaux de diplôme
# --------------------------------------------------------------------------

LEVEL_LABELS = {
    0: "Non précisé",
    1: "Baccalauréat",
    2: "Bac+2",
    3: "Licence (Bac+3)",
    4: "Master / Ingénieur (Bac+5)",
    5: "Doctorat",
}

_LEVEL_PATTERNS = [
    (5, r"doctorat|\bphd\b|doctorate"),
    (4, r"\bmaster\b|\bmsc\b|\bmba\b|ingenieur|engineer|bac ?\+ ?5|cycle ingenieur"),
    (3, r"licence|license|bachelor|bac ?\+ ?3|\blp\b"),
    (2, r"\bdut\b|\bbts\b|deust|\bdeug\b|bac ?\+ ?2|technicien specialise|\bdts\b"),
    (1, r"baccalaureat|\bbac\b"),
]


def detect_levels(text: str) -> list[int]:
    norm = normalize(text)
    return sorted({lvl for lvl, pat in _LEVEL_PATTERNS if re.search(pat, norm)})


def extract_degree_level(text: str, mode: str = "max") -> int:
    """Niveau de diplôme détecté. mode='max' (CV/diplôme) ou 'min' (exigence d'offre)."""
    levels = detect_levels(text)
    if not levels:
        return 0
    return max(levels) if mode == "max" else min(levels)


# --------------------------------------------------------------------------
# Sections d'un CV
# --------------------------------------------------------------------------

_HEADER_RE = re.compile(
    r"^(experiences?(?: professionnelles?)?|formations?|education|"
    r"competences?(?: [a-z]+)?|langues?|certifications?|projets?)$"
)


def _header_key(word: str) -> str:
    w = word.split()[0]
    if w.startswith("exp"):
        return "experience"
    if w.startswith("form") or w.startswith("educ"):
        return "education"
    if w.startswith("comp"):
        return "skills"
    if w.startswith("lang"):
        return "languages"
    if w.startswith("cert"):
        return "certifications"
    return "projects"


def split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        head, sep, tail = line.partition(":")
        nh = normalize(head)
        if sep and _HEADER_RE.match(nh):
            current = _header_key(nh)
            sections.setdefault(current, [])
            if tail.strip():
                sections[current].append(tail.strip())
            continue
        nl = normalize(line.rstrip(":"))
        if _HEADER_RE.match(nl):
            current = _header_key(nl)
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


# --------------------------------------------------------------------------
# Extraction CV
# --------------------------------------------------------------------------

_NOT_A_NAME = re.compile(r"@|\d|curriculum|\bcv\b|http|www", re.I)


def extract_name(text: str) -> str | None:
    m_nom = re.search(r"(?im)^\s*nom\s*:\s*(.+)$", text)
    m_pre = re.search(r"(?im)^\s*pr[ée]nom\s*:\s*(.+)$", text)
    if m_nom and m_pre:
        return f"{m_pre.group(1).strip()} {m_nom.group(1).strip()}"
    for raw in text.splitlines()[:8]:
        line = raw.strip()
        words = line.split()
        if line and 2 <= len(words) <= 4 and not _NOT_A_NAME.search(line) and all(
            re.fullmatch(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*\.?", w) for w in words
        ):
            return line
    return None


def _split_items(lines: list[str]) -> list[str]:
    items: list[str] = []
    for line in lines:
        for part in re.split(r"[,;|•·●▪/]|\s-\s", line):
            part = part.strip(" -–—*\t")
            if part:
                items.append(part)
    return items


def extract_skills(text: str, sections: dict[str, list[str]] | None = None) -> list[str]:
    sections = sections or split_sections(text)
    found: list[str] = list(find_vocab_terms(text, SKILL_VOCAB, skip=AMBIGUOUS_SKILLS))
    known = {canonical_skill(s) for s in found}
    for item in _split_items(sections.get("skills", [])):
        if len(item.split()) <= 4 and len(item) <= 40 and canonical_skill(item) not in known:
            found.append(_SKILL_ALIAS.get(normalize(item), item))
            known.add(canonical_skill(item))
    return found


def extract_languages(text: str, sections: dict[str, list[str]] | None = None) -> list[str]:
    sections = sections or split_sections(text)
    scope = "\n".join(sections.get("languages", [])) or text
    return find_vocab_terms(scope, LANGUAGE_VOCAB)


_RANGE_RE = re.compile(
    r"(?<!\d)((?:19|20)\d{2})\s*(?:-|–|—|à|a|to)\s*((?:19|20)\d{2}|present|aujourd'?hui|now|actuel)",
    re.I,
)
_STATED_EXP_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*\+?\s*(?:ans?|years?)\s*(?:d['’]\s*)?(?:exp[ée]rience|of experience)", re.I)


def extract_experience_years(text: str, sections: dict[str, list[str]] | None = None) -> float:
    m = _STATED_EXP_RE.search(text)
    if m:
        return float(m.group(1).replace(",", "."))
    sections = sections or split_sections(text)
    scope = "\n".join(sections.get("experience", []))
    total = 0.0
    this_year = datetime.now().year
    for start, end in _RANGE_RE.findall(scope):
        end_year = this_year if not end.isdigit() else int(end)
        total += max(0, end_year - int(start))
    return round(total, 1)


def extract_education(text: str, sections: dict[str, list[str]] | None = None) -> list[str]:
    sections = sections or split_sections(text)
    lines = sections.get("education", [])
    if not lines:
        lines = [ln.strip() for ln in text.splitlines() if detect_levels(ln)]
    return lines[:8]


def extract_certifications(text: str, sections: dict[str, list[str]] | None = None) -> list[str]:
    sections = sections or split_sections(text)
    items = sections.get("certifications", [])
    return [i for i in items if len(i) <= 120][:10]


def extract_profile(cv_text: str) -> dict:
    sections = split_sections(cv_text)
    education = extract_education(cv_text, sections)
    levels = detect_levels(" ".join(education)) or detect_levels(cv_text)
    return {
        "candidate_name": extract_name(cv_text),
        "education": education,
        "education_level": max(levels) if levels else 0,
        "experience_years": extract_experience_years(cv_text, sections),
        "skills": extract_skills(cv_text, sections),
        "languages": extract_languages(cv_text, sections),
        "certifications": extract_certifications(cv_text, sections),
    }


# --------------------------------------------------------------------------
# Offre d'emploi
# --------------------------------------------------------------------------


def structure_requirements(offer: dict) -> dict:
    """Structure une offre. Les champs saisis par l'admin font foi ; la description
    ne sert qu'à compléter ceux qui sont vides."""
    desc = offer.get("description") or ""
    degree_text = offer.get("degree_required") or ""
    required = list(offer.get("required_skills") or [])
    if not required:
        required = find_vocab_terms(desc, SKILL_VOCAB)
    desired = list(offer.get("desired_skills") or [])
    languages = list(offer.get("languages") or []) or find_vocab_terms(desc, LANGUAGE_VOCAB)
    experience = float(offer.get("experience_years") or 0)
    if not experience:
        m = _STATED_EXP_RE.search(desc)
        experience = float(m.group(1).replace(",", ".")) if m else 0.0
    return {
        "degree_required": degree_text or None,
        "degree_level": extract_degree_level(degree_text or desc, mode="min"),
        "min_experience_years": experience,
        "required_skills": required,
        "desired_skills": desired,
        "languages": languages,
        "other_requirements": offer.get("other_requirements"),
    }


# --------------------------------------------------------------------------
# Justificatifs (diplôme, CIN)
# --------------------------------------------------------------------------


def _label(text: str, pattern: str) -> str | None:
    m = re.search(rf"(?im)^\s*(?:{pattern})\s*:\s*(.+?)\s*$", text)
    return m.group(1).strip() if m else None


def _holder_name(text: str) -> str | None:
    holder = _label(text, r"titulaire|nom complet|nom et pr[ée]nom")
    if holder:
        return holder
    nom, prenom = _label(text, r"nom"), _label(text, r"pr[ée]nom")
    if nom and prenom:
        return f"{prenom} {nom}"
    return nom


def extract_diploma(text: str) -> dict:
    title = None
    for line in text.splitlines():
        if re.search(r"dipl[oô]me|licence|master|ing[ée]nieur|doctorat|bachelor|dut|bts", line, re.I):
            title = line.strip()
            break
    return {
        "title": title,
        "level": extract_degree_level(title or text, mode="max"),
        "institution": _label(text, r"[ée]tablissement|universit[ée]|[ée]cole"),
        "year": _label(text, r"ann[ée]e d['’]obtention|ann[ée]e|date d['’]obtention"),
        "holder_name": _holder_name(text),
    }


def extract_cin(text: str) -> dict:
    number = None
    m = re.search(r"(?i)cin\s*[:\-]?\s*([A-Z]{1,2}\s?\d{5,7})", text)
    if m:
        number = re.sub(r"\s", "", m.group(1)).upper()
    else:
        m = re.search(r"\b([A-Z]{1,2}\d{5,7})\b", text)
        number = m.group(1) if m else None
    return {"holder_name": _holder_name(text), "cin_number": number}


def mask_cin(number: str | None) -> str | None:
    """Minimisation des données : on ne conserve jamais le numéro complet."""
    if not number:
        return None
    return number[:2] + "*" * max(0, len(number) - 4) + number[-2:]


_PARTICLES = {"el", "al", "de", "du", "le", "la", "ben", "bin"}


def _name_tokens(name: str | None) -> set[str]:
    return {t for t in re.findall(r"[a-z]+", normalize(name or "")) if len(t) > 1 and t not in _PARTICLES}


def names_match(a: str | None, b: str | None) -> bool | None:
    """True/False, ou None si l'un des noms est inconnu."""
    ta, tb = _name_tokens(a), _name_tokens(b)
    if not ta or not tb:
        return None
    if ta == tb:
        return True
    small, big = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    return len(small) >= 2 and small <= big


def compare_documents(profile: dict, diploma: dict, cin: dict) -> dict:
    """Compare CV / diplôme / CIN et produit incohérences + score de conformité."""
    issues: list[dict] = []
    score = 100
    cv_name = profile.get("candidate_name")

    if names_match(cv_name, cin.get("holder_name")) is False:
        issues.append({"type": "nom_cin", "severity": "élevée",
                       "message": f"Le nom du CV (« {cv_name} ») ne correspond pas à celui de la CIN (« {cin.get('holder_name')} »)."})
        score -= 35
    if names_match(cv_name, diploma.get("holder_name")) is False:
        issues.append({"type": "nom_diplome", "severity": "élevée",
                       "message": f"Le nom du CV (« {cv_name} ») ne correspond pas à celui du diplôme (« {diploma.get('holder_name')} »)."})
        score -= 35
    if names_match(cin.get("holder_name"), diploma.get("holder_name")) is False:
        issues.append({"type": "nom_cin_diplome", "severity": "moyenne",
                       "message": "Le nom figurant sur la CIN diffère de celui du diplôme."})
        score -= 15

    cv_level, dip_level = profile.get("education_level", 0), diploma.get("level", 0)
    if cv_level and dip_level and cv_level != dip_level:
        if cv_level > dip_level:
            issues.append({"type": "niveau_diplome", "severity": "élevée",
                           "message": f"Le CV déclare un niveau « {LEVEL_LABELS[cv_level]} » alors que le diplôme fourni indique « {LEVEL_LABELS[dip_level]} »."})
            score -= 25
        else:
            issues.append({"type": "niveau_diplome", "severity": "faible",
                           "message": f"Le diplôme fourni (« {LEVEL_LABELS[dip_level]} ») est supérieur au niveau déclaré dans le CV."})
            score -= 5

    if not cin.get("cin_number"):
        issues.append({"type": "cin_illisible", "severity": "moyenne",
                       "message": "Le numéro de CIN n'a pas pu être lu ou n'a pas un format valide."})
        score -= 15
    if not diploma.get("title"):
        issues.append({"type": "diplome_illisible", "severity": "moyenne",
                       "message": "L'intitulé du diplôme n'a pas pu être identifié."})
        score -= 15

    score = max(0, score)
    level = "conforme" if score >= 80 else "à vérifier" if score >= 50 else "non conforme"
    return {"inconsistencies": issues, "conformity_score": score, "conformity_level": level}
