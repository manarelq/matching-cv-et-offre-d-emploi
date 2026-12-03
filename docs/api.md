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
