# Architecture

```
Navigateur ─> Frontend React ─(/api)─> API FastAPI ──> Base de données
                                            │
                              POST /admin/applications/{id}/process
                                            ▼
                                BackgroundTasks → Orchestrateur LangGraph
```

## Workflow des agents

```mermaid
flowchart TD
  A[Déclenchement par l'administrateur] --> J[Agent 1 · Job Requirement]
  A --> C[Agent 2 · CV Extraction]
  C --> V[Agent 3 · Document Verification]
  J --> M[Agent 4 · Matching]
  V --> M
  M --> R[Agent 5 · Report]
  R --> DB[(Résultats en base)]
```

| Agent | Fichier | Méthode |
|---|---|---|
| 1 Job Requirement | `agents/job_requirement.py` | champs de l'offre (font foi) + LLM pour compléter |
| 2 CV Extraction | `agents/cv_extraction.py` | LLM, repli heuristique (`services/heuristics.py`) |
| 3 Document Verification | `agents/document_verification.py` | extraction regex (LLM optionnel) + comparaison **déterministe** |
| 4 Matching | `agents/matching.py` | **déterministe** (`services/scoring.py`) : même dossier, même score |
| 5 Report | `agents/report.py` | rapport construit à partir des faits ; le LLM ne reformule que synthèse et conclusion |

Chaque sortie est validée par un schéma Pydantic (`schemas/agents.py`) avant de passer à l'agent suivant.
Chaque exécution enregistre une **trace** (agent, source `llm`/`heuristic`/`rules`, durée, avertissement).

## Cycle de vie d'une candidature

`pending` (En attente de traitement) → `processing` (En cours) → `done` (Analyse terminée) ou `error`
(Erreur de traitement) → relance admin → `processing`. Le dépôt ne lance jamais l'analyse.
Au redémarrage, une candidature restée `processing` passe en `error` (relançable).

## Choix de conception

- **Score explicable** : pas de LLM dans le calcul, chaque critère est justifié dans le rapport.
- **Équité** : seuls des critères professionnels entrent dans le score ; les prompts interdisent d'extraire genre, âge, nationalité, photo.
- **Minimisation des données** : numéro de CIN masqué avant stockage ; date de naissance jamais extraite.
- **Contrôle d'accès** : rôles `admin` / `candidate` ; un candidat ne voit que son dossier et un résultat limité
  (score, compétences, message général de conformité) ; documents téléchargeables par leur propriétaire et l'admin seulement.
- **Fichiers** : extension, taille (5 Mo) et signature réelle du fichier vérifiées ; noms de stockage aléatoires.
