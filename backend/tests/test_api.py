"""Parcours de bout en bout (mode LLM « mock »). Les tests s'exécutent dans l'ordre du fichier."""
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"
ADMIN = ("admin@test.local", "Admin12345!")
DEMO_PASSWORD = "Candidat123!"


def auth(client, email, password):
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_public_offers_and_search(client):
    assert len(client.get("/offers").json()) == 2
    assert [o["title"] for o in client.get("/offers", params={"q": "Data"}).json()] == ["Data Analyst"]


def test_draft_offer_is_not_public_until_published(client):
    admin = auth(client, *ADMIN)
    oid = client.post("/admin/offers", json={"title": "Brouillon test"}, headers=admin).json()["id"]
    assert client.get(f"/offers/{oid}").status_code == 404
    assert client.post(f"/admin/offers/{oid}/publish", headers=admin).status_code == 200
    assert client.get(f"/offers/{oid}").status_code == 200
    assert client.post(f"/admin/offers/{oid}/close", headers=admin).status_code == 200
    assert client.get(f"/offers/{oid}").status_code == 404


def test_roles_are_enforced(client):
    assert client.get("/admin/applications").status_code == 401
    cand = auth(client, "salma.alaoui@example.test", DEMO_PASSWORD)
    assert client.get("/admin/applications", headers=cand).status_code == 403


def test_application_is_pending_and_not_analysed(client):
    cand = auth(client, "salma.alaoui@example.test", DEMO_PASSWORD)
    apps = client.get("/applications/me", headers=cand).json()
    assert apps[0]["status"] == "pending" and apps[0]["global_score"] is None


def test_submit_application_validations(client):
    r = client.post("/auth/register", json={"first_name": "Test", "last_name": "Candidat",
                                            "email": "nouveau@example.test", "password": "Motdepasse1"})
    assert r.status_code == 201
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    folder = DATA / "samples" / "salma_alaoui"

    def files(cv_name="cv.docx", cv_bytes=None):
        return {
            "cv": (cv_name, cv_bytes if cv_bytes is not None else (folder / "cv.docx").read_bytes()),
            "diploma": ("diplome.pdf", (folder / "diplome.pdf").read_bytes()),
            "cin": ("cin.pdf", (folder / "cin.pdf").read_bytes()),
        }

    assert client.post("/applications", data={"offer_id": 1}, files=files("cv.exe"), headers=headers).status_code == 422
    assert client.post("/applications", data={"offer_id": 1}, files=files("cv.pdf", b"pas un pdf"), headers=headers).status_code == 422
    ok = client.post("/applications", data={"offer_id": 1}, files=files(), headers=headers)
    assert ok.status_code == 201 and ok.json()["status"] == "processing"  # 1re analyse lancée automatiquement
    assert client.post("/applications", data={"offer_id": 1}, files=files(), headers=headers).status_code == 409


def test_admin_triggers_workflow_and_sees_full_report(client):
    admin = auth(client, *ADMIN)
    assert client.post("/admin/applications/1/process", headers=admin).status_code == 200
    a = client.get("/admin/applications/1", headers=admin).json()
    assert a["status"] == "done" and a["global_score"] >= 90
    assert client.post("/admin/applications/1/process", headers=admin).status_code == 409  # déjà analysée
    report = client.get("/admin/applications/1/report", headers=admin).json()
    assert {"requirements", "profile", "verification", "analysis", "report"} <= report.keys()
    assert len(report["analysis"]["trace"]) == 5  # 5 agents exécutés


def test_candidate_sees_limited_result_only(client):
    salma = auth(client, "salma.alaoui@example.test", DEMO_PASSWORD)
    result = client.get("/applications/1/result", headers=salma).json()
    assert result["global_score"] >= 90 and "inconsistencies" not in result and "report" not in result
    imane = auth(client, "imane.bennani@example.test", DEMO_PASSWORD)
    assert client.get("/applications/1/result", headers=imane).status_code == 404  # dossier d'un autre candidat
    assert client.get("/applications/1/documents/1", headers=imane).status_code == 404


def test_batch_inconsistency_and_controlled_error(client):
    admin = auth(client, *ADMIN)
    r = client.post("/admin/applications/process", json={"application_ids": [2, 3, 4, 5, 999]}, headers=admin).json()
    assert sorted(r["started"]) == [2, 3, 4, 5] and r["skipped"][0]["id"] == 999

    karim = client.get("/admin/applications/4/report", headers=admin).json()
    assert karim["verification"]["conformity_level"] == "non conforme"
    assert any(i["type"] == "nom_cin" for i in karim["verification"]["inconsistencies"])

    nadia = client.get("/admin/applications/5", headers=admin).json()
    assert nadia["status"] == "error" and nadia["error_message"]
    assert client.post("/admin/applications/5/retry", headers=admin).status_code == 200  # relance possible
    assert client.get("/admin/stats", headers=admin).json()["applications_by_status"]["done"] >= 4


def test_offer_suggestions_and_accent_insensitive_search(client):
    # Clic dans la barre (aucune saisie) : les offres récentes sont proposées.
    all_sugg = client.get("/offers/suggestions").json()
    assert len(all_sugg) >= 2 and {"id", "title", "location"} <= set(all_sugg[0])
    assert "description" not in all_sugg[0]
    # Limite respectée.
    assert len(client.get("/offers/suggestions", params={"limit": 1}).json()) == 1
    # Insensible aux accents et recherche dans les compétences.
    assert [o["title"] for o in client.get("/offers/suggestions", params={"q": "developpeur"}).json()] == ["Développeur Full Stack"]
    assert [o["title"] for o in client.get("/offers", params={"q": "power bi"}).json()] == ["Data Analyst"]
    # Ville.
    assert client.get("/offers/suggestions", params={"q": "data", "location": "rabat"}).json() == []
    # La route ne doit pas être confondue avec /offers/{id}.
    assert client.get("/offers/suggestions").status_code == 200
