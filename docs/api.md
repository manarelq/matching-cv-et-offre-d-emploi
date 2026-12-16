# API (aperçu) — documentation interactive : `/docs`

Routes sans préfixe côté backend ; le frontend les appelle via `/api/...` (proxy Vite / nginx qui retire `/api`).

| Méthode | Route | Rôle | Fonction |
|---|---|---|---|
| GET | `/offers?q=&location=` | public | Lister/rechercher les offres publiées |
| GET | `/offers/suggestions?q=&location=&limit=` | public | Suggestions légères (id, titre, ville…) pour la barre de recherche ; sans `q`, offres récentes |
| GET | `/offers/{id}` | public | Détail d'une offre publiée |
| POST | `/auth/register` | public | Créer un compte candidat |
| POST | `/auth/login` | public | Se connecter (JWT) |
| GET/PUT | `/auth/me` | connecté | Lire / modifier son profil |
| POST | `/applications` | candidat | Déposer une candidature (multipart : `offer_id`, `message`, `cv`, `diploma`, `cin`) |
| GET | `/applications/me` | candidat | Mes candidatures |
| GET | `/applications/{id}/result` | candidat | Résultat autorisé (score, compétences, conformité générale) |
| GET | `/applications/{id}/documents/{doc_id}` | propriétaire / admin | Télécharger un document |
| GET/POST | `/admin/offers` | admin | Lister / créer (brouillon) |
| GET/PUT | `/admin/offers/{id}` | admin | Lire / modifier |
| POST | `/admin/offers/{id}/publish` · `/close` | admin | Publier / clôturer |
| GET | `/admin/applications?status=&offer_id=` | admin | Lister les candidatures |
| POST | `/admin/applications/{id}/process` | admin | **Déclencher** le workflow IA |
| POST | `/admin/applications/process` | admin | Traitement par lot `{"application_ids": [...]}` (bonus) |
| POST | `/admin/applications/{id}/retry` | admin | Relancer une candidature en erreur |
| GET | `/admin/applications/{id}/report` | admin | Rapport complet |
| GET | `/admin/stats` | admin | Statistiques (bonus) |

## Décision et entretiens

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/admin/offers/applicants` | Nombre de candidats par offre (aperçu) |
| POST | `/admin/applications/{id}/accept` | Accepte + email avec lien du calendrier |
| POST | `/admin/applications/{id}/reject` | Refuse + email, libère le jour réservé |
| GET | `/admin/interviews` | Jours ouverts, capacité, réservations |
| PUT | `/admin/interviews/days` | Ouvre/met à jour des jours `{dates, capacity, note}` |
| DELETE | `/admin/interviews/days/{date}` | Ferme un jour (refusé s'il est réservé) |
| GET | `/interviews/{token}` | Calendrier du candidat accepté (jours complets : `available=false`) |
| POST | `/interviews/{token}/book` | Réserve un jour `{date}` (refusé si complet/fermé/passé) |

## Notifications, modification du dossier, préférences

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/applications` | Dépose la candidature **et lance l'analyse automatiquement** |
| PUT | `/applications/{id}` | Le candidat modifie message/documents (409 si analyse en cours ou décision prise) ; repasse « pending » |
| GET | `/notifications` | Notifications du candidat connecté + nombre de non lues |
| GET | `/notifications/unread-count` | Compteur léger (cloche) |
| POST | `/notifications/{id}/read` · `/notifications/read-all` | Marquer comme lu |
| PUT | `/auth/me` | Inclut `notify_email` / `notify_inapp` (au moins un `true`) |
| GET | `/admin/applications` | Triée par score décroissant, sans score en dernier |
