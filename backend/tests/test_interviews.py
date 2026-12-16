"""Décision (accepter/refuser) + calendrier d'entretien : jours ouverts, jours complets non réservables."""
from datetime import timedelta

from app.services.interviews import today
from tests.test_api import ADMIN, DEMO_PASSWORD, auth


def _iso(n):
    return (today() + timedelta(days=n)).isoformat()


def _apps(client, admin):
    return {a["candidate"]["email"]: a for a in client.get("/admin/applications", headers=admin).json()}


def test_accept_creates_token_and_calendar_only_shows_open_days(client):
    admin = auth(client, *ADMIN)
    a = _apps(client, admin)["salma.alaoui@example.test"]
    r = client.post(f"/admin/applications/{a['id']}/accept", headers=admin)
    assert r.status_code == 200 and r.json()["decision"] == "accepted"
    assert client.post(f"/admin/applications/{a['id']}/accept", headers=admin).status_code == 409

    cand = auth(client, "salma.alaoui@example.test", DEMO_PASSWORD)
    mine = next(x for x in client.get("/applications/me", headers=cand).json() if x["id"] == a["id"])
    token = mine["interview_token"]
    assert token and mine["decision"] == "accepted"

    # Aucun jour ouvert pour l'instant
    assert client.get(f"/interviews/{token}").json()["days"] == []
    # Le recruteur ouvre 2 jours (capacité 1)
    assert client.put("/admin/interviews/days", json={"dates": [_iso(3), _iso(4)], "capacity": 1}, headers=admin).status_code == 200
    days = client.get(f"/interviews/{token}").json()["days"]
    assert [d["date"] for d in days] == [_iso(3), _iso(4)] and all(d["available"] for d in days)

    # Réservation, puis jour passé / non ouvert refusés
    assert client.post(f"/interviews/{token}/book", json={"date": _iso(3)}).status_code == 200
    assert client.post(f"/interviews/{token}/book", json={"date": _iso(9)}).status_code == 409
    assert client.post(f"/interviews/{token}/book", json={"date": _iso(-1)}).status_code == 400


def test_full_day_is_not_bookable_by_someone_else(client):
    admin = auth(client, *ADMIN)
    apps = _apps(client, admin)
    b = apps["youssef.tazi@example.test"]
    client.post(f"/admin/applications/{b['id']}/accept", headers=admin)
    cand = auth(client, "youssef.tazi@example.test", DEMO_PASSWORD)
    token = next(x for x in client.get("/applications/me", headers=cand).json() if x["id"] == b["id"])["interview_token"]

    days = {d["date"]: d for d in client.get(f"/interviews/{token}").json()["days"]}
    assert days[_iso(3)]["available"] is False  # complet (Salma)
    assert days[_iso(4)]["available"] is True
    assert client.post(f"/interviews/{token}/book", json={"date": _iso(3)}).status_code == 409
    assert client.post(f"/interviews/{token}/book", json={"date": _iso(4)}).status_code == 200

    # Le jour réservé ne peut pas être fermé ; un jour libre si
    assert client.delete(f"/admin/interviews/days/{_iso(3)}", headers=admin).status_code == 409
    client.put("/admin/interviews/days", json={"dates": [_iso(10)], "capacity": 2}, headers=admin)
    assert client.delete(f"/admin/interviews/days/{_iso(10)}", headers=admin).status_code == 204


def test_reject_frees_the_slot_and_invalid_token(client):
    admin = auth(client, *ADMIN)
    a = _apps(client, admin)["salma.alaoui@example.test"]
    assert client.post(f"/admin/applications/{a['id']}/reject", headers=admin).json()["interview_date"] is None
    cal = {d["date"]: d for d in client.get("/admin/interviews", headers=admin).json()}
    assert cal[_iso(3)]["booked"] == 0 and cal[_iso(3)]["full"] is False
    assert client.get("/interviews/not-a-token").status_code == 404
    # un candidat refusé ne peut plus ouvrir le calendrier
    cand = auth(client, "salma.alaoui@example.test", DEMO_PASSWORD)
    mine = next(x for x in client.get("/applications/me", headers=cand).json() if x["id"] == a["id"])
    assert mine["interview_token"] is None


def test_offers_applicants_summary(client):
    admin = auth(client, *ADMIN)
    data = client.get("/admin/offers/applicants", headers=admin).json()
    assert sum(v["count"] for v in data.values()) >= 5
