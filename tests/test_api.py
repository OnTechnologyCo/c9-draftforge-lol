"""API integration tests for C9 DraftForge FastAPI server."""
from fastapi.testclient import TestClient

from draftforge.api import app

client = TestClient(app)


def test_health_and_meta():
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["matches_loaded"] >= 11
    assert "Team Liquid" in data["teams_available"]

    m = client.get("/api/meta")
    assert m.status_code == 200
    assert len(m.json()["sequence"]) == 20
    assert "Sejuani" in m.json()["champions"]


def test_scouting_endpoint_returns_how_to_win():
    r = client.get("/api/scouting/Team Liquid")
    assert r.status_code == 200
    body = r.json()
    assert body["report"]["team"] == "Team Liquid"
    assert body["report"]["fearless_dropoff_pct"] > 50.0
    assert any(i["category"] == "FEARLESS_PINCH" for i in body["how_to_win"])

    missing = client.get("/api/scouting/UnknownTeam")
    assert missing.status_code == 404


def test_draft_evaluate_and_fearless_lock_step():
    # Step 1: apply BB1 ban
    r1 = client.post(
        "/api/draft/step",
        json={
            "blue_team": "Cloud9",
            "red_team": "Team Liquid",
            "best_of": 5,
            "current_game": 2,
            "prior_games_picks": {
                1: ["KSante", "Sejuani", "Orianna", "Varus", "Rell", "Rumble", "Vi", "Ahri", "Kalista", "Renata"]
            },
            "champion": "Skarner",
        },
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["applied"]["slot"] == "BB1"
    assert "Sejuani" in d1["state"]["fearless_locked"]
    assert len(d1["recommendations"]) == 5

    # Step 2: attempt to ban/pick a Fearless-locked champion -> 400
    r_bad = client.post(
        "/api/draft/step",
        json={
            "blue_team": "Cloud9",
            "red_team": "Team Liquid",
            "best_of": 5,
            "current_game": 2,
            "prior_games_picks": {1: ["Sejuani"]},
            "champion": "Sejuani",
        },
    )
    assert r_bad.status_code == 400
    assert "Fearless-locked" in r_bad.json()["detail"]


def test_coach_room_html_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "C9 DraftForge" in r.text
