# Calcul du score

`Score global = Σ poids × sous-score` (sous-scores de 0 à 100). Pondérations de la fiche technique, modifiables
dans `backend/app/services/scoring.py` (`WEIGHTS`) à condition de documenter le changement.

| Critère | Poids | Règle du sous-score |
|---|---|---|
| Compétences obligatoires | 40 % | trouvées / demandées (alias gérés : Postgres = PostgreSQL, PowerBI = Power BI…) |
| Expérience | 20 % | min(années constatées / années demandées, 1) |
| Diplôme / formation | 15 % | niveau ≥ exigé : 100 · un niveau en dessous : 60 · moins : 20 · inconnu : 0 (le niveau du diplôme fourni prime sur celui du CV) |
| Compétences souhaitées | 10 % | trouvées / souhaitées |
| Langues | 5 % | trouvées / demandées |
| Cohérence des documents | 10 % | 100 moins pénalités : nom CIN ≠ CV −35 · nom diplôme ≠ CV −35 · niveau du CV > diplôme −25 · CIN/diplôme illisible −15 · CIN ≠ diplôme −15 |

Un critère non demandé par l'offre vaut 100. Seuils d'interprétation (indicatifs, à valider) :
≥ 75 fortement adéquat · 55–74 partiellement adéquat · < 55 peu adéquat ; tempéré en « sous réserve de
vérification des documents » si la conformité n'est pas « conforme ».

**Correction du rapport de conception** : l'exemple chiffré (sous-scores 80, 100, 100, 50, 100, 90) donne
**86,0** et non 85,5 (32 + 20 + 15 + 5 + 5 + 9).
