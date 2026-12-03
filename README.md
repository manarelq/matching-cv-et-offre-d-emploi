<<<<<<< HEAD
# Agentic Recruitment – matching CV ↔ offre d'emploi

Plateforme de recrutement pilotée par l'**Agentic AI** : le recruteur publie des offres, les candidats déposent
CV / diplôme / CIN, puis l'administrateur **déclenche explicitement** un workflow de 5 agents qui produit un
score explicable et un rapport. La décision finale reste humaine.

## Stack

| Couche | Choix |
|---|---|
| Frontend | React 18 + Vite + React Router |
| Backend / API | Python, FastAPI, SQLAlchemy 2 |
| Base de données | SQLite (dev) · PostgreSQL 16 (Docker) |
| Agents / orchestration | LangGraph (repli séquentiel intégré si absent) |
| LLM | `mock` (heuristiques, sans clé) · Anthropic Claude (API) · Ollama (local) |
| Lecture des documents | pdfplumber, python-docx, OCR Tesseract optionnel |
| Tâches asynchrones | FastAPI `BackgroundTasks` |
| Emails | SMTP / Mailtrap (simulés dans les logs sans `SMTP_HOST`) |
| Authentification | JWT + bcrypt, contrôle d'accès par rôle |
| Déploiement | Docker / Docker Compose |

## Arborescence

```
Agentic-Recruitment/
├── backend/
│   ├── app/
│   │   ├── main.py            # application FastAPI
│   │   ├── config.py · database.py · security.py · deps.py
│   │   ├── api/               # auth, offers (public), applications (candidat), admin
│   │   ├── models/            # tables SQLAlchemy
│   │   ├── schemas/           # schémas Pydantic (API + JSON échangés entre agents)
│   │   ├── agents/            # 5 agents + orchestrateur LangGraph
│   │   └── services/          # LLM, lecture de documents, scoring, traitement, emails, seed
│   ├── tests/
│   ├── requirements.txt · Dockerfile
├── frontend/                  # React (Vite)
├── data/                      # offres + candidats FICTIFS et générateur de documents
├── docs/
└── docker-compose.yml
```

## Lancement avec Docker

```bash
cp .env.example .env            # puis adapter les secrets
docker compose up --build
docker compose exec backend python -m app.services.seed   # données de démonstration
```

Application : http://localhost:3000 · API / Swagger : http://localhost:8000/docs

## Lancement en local (sans Docker)

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
python -m app.services.seed                                # admin + 122 offres + 5 candidatures fictives
uvicorn app.main:app --reload                              # http://localhost:8000/docs

# Frontend (autre terminal)
cd frontend
npm install
npm run dev                                                # http://localhost:5173
```

## Ajouter beaucoup d'offres (100+)

`seed` charge automatiquement les offres de `data/offers.json` et `data/offers_extra.json` (122 offres au total). Si la base contient déjà les 2 anciennes offres, relancer `seed` ajoute les offres manquantes sans supprimer les données existantes. Pour ajouter encore plus d’offres :

```bash
python data/generate_offers.py 120                         # (re)génère data/offers_extra.json (offres fictives)
cd backend
python -m app.services.import_offers ../data/offers_extra.json
# Docker : docker compose exec backend python -m app.services.import_offers /data/offers_extra.json
```

Le même script importe vos propres offres au format `.json` (comme `offers.json`) ou `.csv` (listes séparées par `;`).
Les doublons (titre + ville) sont ignorés ; `--draft` crée les offres en brouillon au lieu de les publier.

## Comptes de démonstration

| Rôle | Email | Mot de passe |
|---|---|---|
| Administrateur | `admin@recruitment.local` | `Admin12345!` (variables `ADMIN_EMAIL` / `ADMIN_PASSWORD`) |
| Candidats (5) | `salma.alaoui@example.test`, `youssef.tazi@example.test`, `imane.bennani@example.test`, `karim.idrissi@example.test`, `nadia.chraibi@example.test` | `Candidat123!` |

**Changez ces identifiants hors démonstration.**

## Scénario de démonstration

1. Connectez-vous en administrateur → *Candidatures* : 5 dossiers « En attente de traitement » (aucune analyse n'a démarré).
2. Sélectionnez-les → **Lancer le traitement** : le statut passe à « En cours », puis « Analyse terminée ».
3. Ouvrez les rapports. Cas couverts par le jeu de données :

| Candidat | Cas de test | Résultat attendu (mode `mock`) |
|---|---|---|
| Salma Alaoui | profil très adéquat | score 100, documents conformes |
| Youssef Tazi | compétences manquantes + expérience insuffisante | score ≈ 53, Python et Power BI manquants |
| Imane Bennani | profil full stack très adéquat | score 100 |
| Karim El Idrissi | incohérences volontaires (niveau de diplôme, nom sur la CIN) | documents « non conforme », recommandation sous réserve |
| Nadia Chraibi | diplôme sans texte exploitable (scan) | statut « Erreur de traitement », relance possible |

## Utiliser un vrai LLM

Dans `.env` :
```
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=...
ANTHROPIC_MODEL=claude-sonnet-5-5
```
ou `LLM_PROVIDER=ollama` (modèle local). Si l'appel échoue, l'agent retombe sur ses heuristiques et le
signale dans la trace du rapport. **Confidentialité :** par défaut le diplôme et la CIN ne sont jamais envoyés
à un LLM (`LLM_SEND_IDENTITY_DOCUMENTS=false`) ; le CV, lui, l'est.

## Tests

```bash
cd backend && pytest
```
`test_heuristics.py` (extraction, score, lecture de documents) et `test_api.py` (parcours complet avec contrôle des rôles).

Pour régénérer les documents fictifs : `python data/generate_samples.py`.

## Limites connues

- Extraction heuristique en mode `mock` : adaptée aux CV de test, moins robuste sur des CV réels (utiliser un LLM).
- OCR : activer `OCR_ENABLED=true` et installer Tesseract + `pytesseract` + `Pillow` pour les documents scannés.
- Les migrations de base ne sont pas gérées (tables créées au démarrage) ; ajouter Alembic pour une mise en production.
- Fichiers stockés sur disque (volume Docker) ; prévoir une politique de conservation.
=======
# matching-cv-et-offre-d-emploi
>>>>>>> 3dd02a4df30284b400453339a01106228e272ccb
