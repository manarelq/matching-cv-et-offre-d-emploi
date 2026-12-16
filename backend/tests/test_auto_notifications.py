"""Lancement automatique au dépôt, modification par le candidat (relance par l'admin), tri par score, notifications."""
from tests.test_api import ADMIN, DATA, auth

FOLDER = DATA / "samples" / "salma_alaoui"


def _files():
    return {"cv": ("cv.docx", (FOLDER / "cv.docx").read_bytes()),
            "diploma": ("diplome.pdf", (FOLDER / "diplome.pdf").read_bytes()),
            "cin": ("cin.pdf", (FOLDER / "cin.pdf").read_bytes())}


def _register(client, email):
    r = client.post("/auth/register", json={"first_name": "Auto", "last_name": "Test", "email": email,
                                            "password": "Motdepasse1"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _mine(client, h, offer_id=2):
    return next(a for a in client.get("/applications/me", headers=h).json() if a["offer_id"] == offer_id)


def test_first_launch_is_automatic_then_candidate_edit_needs_admin_relaunch(client):
    h = _register(client, "auto@example.test")
    r = client.post("/applications", data={"offer_id": 2, "message": "Bonjour"}, files=_files(), headers=h)
    assert r.status_code == 201
    a = _mine(client, h)
    assert a["status"] == "done" and a["global_score"] is not None  # analysée sans action de l'admin

    # Modification : message + nouveau CV -> ancienne analyse retirée, repasse « en attente »
    r = client.put(f"/applications/{a['id']}", data={"message": "Message corrigé"},
                   files={"cv": ("cv2.docx", (FOLDER / "cv.docx").read_bytes())}, headers=h)
    assert r.status_code == 200
    out = r.json()
    assert out["status"] == "pending" and out["global_score"] is None and out["modified_at"] and out["can_edit"]
    assert out["message"] == "Message corrigé"
    assert client.put(f"/applications/{a['id']}", data={"message": "Message corrigé"}, headers=h).status_code == 422

    admin = auth(client, *ADMIN)
    adm = client.get(f"/admin/applications/{a['id']}", headers=admin).json()
    assert adm["status"] == "pending" and len(adm["documents"]) == 3 and adm["modified_at"]
    assert any(d["original_name"] == "cv2.docx" for d in adm["documents"])
    # Seul l'admin relance
    assert client.post(f"/admin/applications/{a['id']}/process", headers=admin).status_code == 200
    assert client.get(f"/admin/applications/{a['id']}", headers=admin).json()["status"] == "done"


def test_admin_list_sorted_by_score_desc_unscored_last(client):
    admin = auth(client, *ADMIN)
    rows = client.get("/admin/applications", headers=admin).json()
    scored = [r["global_score"] for r in rows if r["global_score"] is not None]
    assert len(scored) >= 2 and scored == sorted(scored, reverse=True)
    first_none = next((i for i, r in enumerate(rows) if r["global_score"] is None), len(rows))
    assert all(r["global_score"] is None for r in rows[first_none:])  # aucun score après un « sans score »


def test_notifications_in_app_and_preferences(client):
    h = auth(client, "auto@example.test", "Motdepasse1")
    admin = auth(client, *ADMIN)
    kinds = {n["kind"] for n in client.get("/notifications", headers=h).json()["items"]}
    assert {"application_received", "analysis_done", "application_updated"} <= kinds

    app_id = _mine(client, h)["id"]
    client.post(f"/admin/applications/{app_id}/accept", headers=admin)
    data = client.get("/notifications", headers=h).json()
    accepted = next(n for n in data["items"] if n["kind"] == "accepted")
    assert accepted["link"].startswith("/interview/") and not accepted["read"] and data["unread"] >= 1
    assert client.post(f"/notifications/{accepted['id']}/read", headers=h).json()["read"] is True
    assert client.post("/notifications/read-all", headers=h).json()["unread"] == 0
    assert client.get("/notifications/unread-count", headers=h).json() == {"unread": 0}

    # Une décision rend le dossier non modifiable
    assert client.put(f"/applications/{app_id}", data={"message": "trop tard"}, headers=h).status_code == 409

    # Isolation : un autre candidat ne voit pas ces notifications
    other = auth(client, "salma.alaoui@example.test", "Candidat123!")
    assert accepted["id"] not in {n["id"] for n in client.get("/notifications", headers=other).json()["items"]}
    assert client.post(f"/notifications/{accepted['id']}/read", headers=other).status_code == 404

    # Préférences : au moins un mode ; si « espace candidat » est coupé, plus de notification affichée
    assert client.put("/auth/me", json={"notify_email": False, "notify_inapp": False}, headers=h).status_code == 422
    r = client.put("/auth/me", json={"notify_inapp": False}, headers=h)
    assert r.status_code == 200 and r.json()["notify_inapp"] is False and r.json()["notify_email"] is True
    before = client.get("/notifications", headers=h).json()["items"]
    client.post(f"/admin/applications/{app_id}/reject", headers=admin)
    assert client.get("/notifications", headers=h).json()["items"] == before
