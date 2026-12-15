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


def test_grid_jsonl_stream_endpoint():
    sample_jsonl = "\n".join(
        [
            '{"seriesId":"999001","sequenceNumber":1,"events":[{"type":"team-banned-character","actor":{"state":{"name":"Cloud9"}},"target":{"state":{"name":"Skarner"}}},{"type":"team-picked-character","actor":{"state":{"name":"Cloud9"}},"target":{"state":{"name":"Sejuani"}}}]}',
            '{"seriesId":"999001","sequenceNumber":2,"events":[{"type":"team-killed-voidgrub","actor":{"state":{"name":"Cloud9"}},"target":{"state":{"name":"voidgrub"}}},{"type":"team-won-game","actor":{"state":{"name":"Cloud9"}},"includesFullState":true,"seriesState":{"valid":true,"games":[{"id":"g1"}]}}]}',
        ]
    )
    r = client.post("/api/grid/jsonl", json={"jsonl": sample_jsonl})
    assert r.status_code == 200
    body = r.json()
    assert body["series_id"] == "999001"
    assert body["valid"] is True
    assert body["games_seen"] == 1
    assert "Sejuani" in body["fearless_locked_champions"]
    assert body["team_bans"]["Cloud9"] == ["Skarner"]
    assert body["team_objectives"]["Cloud9"]["voidgrub"] == 1

    r_bad = client.post("/api/grid/jsonl", json={"jsonl": "{not valid json"})
    assert r_bad.status_code == 400


def test_health_version_matches_app():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["version"] == app.version


def test_series_pinch_analysis_endpoint():
    r = client.post(
        "/api/series/pinch-analysis",
        json={
            "team_name": "Team Liquid",
            "fearless_locked": ["Sejuani", "Vi", "Orianna", "Varus"],
            "current_bans": ["Skarner"],
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["team"] == "Team Liquid"
    assert body["fearless_locked_count"] == 4
    assert body["current_bans_count"] == 1
    assert body["most_pinched_role"] in ("TOP", "JGL", "MID", "BOT", "SUP")
    assert len(body["recommended_pinch_bans"]) >= 1
    assert "Sejuani" in body["roles"]["JGL"]["locked_or_banned"]

    r_missing = client.post("/api/series/pinch-analysis", json={"team_name": "NoSuchTeam"})
    assert r_missing.status_code == 404


def test_scouting_coach_brief_endpoint():
    r_json = client.get("/api/scouting/Team Liquid/brief?fearless_locked=Sejuani,Orianna")
    assert r_json.status_code == 200
    body = r_json.json()
    assert body["team"] == "Team Liquid"
    assert "# C9 DraftForge — Pre-Match Coach Brief vs Team Liquid" in body["markdown"]
    assert "## Fearless Role Pinch Analysis" in body["markdown"]

    r_md = client.get("/api/scouting/Team Liquid/brief?format=markdown")
    assert r_md.status_code == 200
    assert "text/markdown" in r_md.headers["content-type"]
    assert "How to Win — Counter Plan" in r_md.text
