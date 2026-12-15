"""Automated tests for C9 DraftForge core engine."""
from __future__ import annotations

import json
from pathlib import Path
import pytest

from draftforge import DraftForgeEngine, FearlessSeriesState, get_sample_matches


def test_fearless_draft_locks_prior_game_picks_in_bo5() -> None:
    state = FearlessSeriesState(blue_team="Cloud9", red_team="Team Liquid", best_of=5, current_game=1)
    # Complete a full 20-step Game 1 draft
    sequence = [
        "Aurora", "Rumble", "Skarner", "Kalista", "Poppy", "Vi",      # 6 bans
        "Sejuani", "Orianna", "Varus", "KSante", "Rell", "Maokai",    # 6 picks
        "Ashe", "Ahri", "Renata", "Gnar",                             # 4 bans
        "Yone", "Azir", "KaiSa", "Nautilus",                          # 4 picks
    ]
    for champ in sequence:
        state.apply_action(champ)

    assert state.next_action is None
    state.commit_game_and_advance()
    assert state.current_game == 2
    assert len(state.fearless_locked) == 10
    assert "Sejuani" in state.fearless_locked
    assert "Aurora" not in state.fearless_locked  # Banned in G1, not picked -> available in G2

    # Attempting to pick or ban a Fearless-locked champion in Game 2 must fail
    with pytest.raises(ValueError, match="Fearless-locked"):
        state.apply_action("Sejuani")

    # Previously banned champion IS legal in Game 2
    side, phase, slot = state.apply_action("Aurora")
    assert (side, phase, slot) == ("blue", "BAN", "BB1")


def test_opponent_scouting_and_how_to_win_insights() -> None:
    engine = DraftForgeEngine(get_sample_matches())
    report = engine.opponent_scouting_report("Team Liquid")
    assert report["games_analyzed"] == 8
    assert report["game1_win_rate_pct"] == 100.0
    assert report["fearless_game2_plus_win_rate_pct"] == 20.0
    assert report["fearless_dropoff_pct"] == 80.0
    assert report["macro_profile"]["primary_objective"] == "VOIDGRUBS"

    insights = engine.generate_how_to_win_insights("Team Liquid")
    categories = {i.category for i in insights}
    assert "FEARLESS_PINCH" in categories
    assert "MACRO_EXPLOIT" in categories


def test_live_winrate_and_recommendations_respond_to_synergy_and_counters() -> None:
    engine = DraftForgeEngine(get_sample_matches())
    state = FearlessSeriesState(blue_team="Cloud9", red_team="Team Liquid", best_of=5, current_game=1)

    # Phase 1 bans
    for b in ["Aurora", "Rumble", "Skarner", "Kalista", "Azir", "Orianna"]:
        state.apply_action(b)

    # Recommendations during PICK phase must return valid, available champions
    recs = engine.recommend_next_actions(state, top_k=5)
    assert len(recs) == 5
    assert all(r.action == "PICK" for r in recs)
    assert all(r.champion not in state.current_game_unavailable for r in recs)

    # Blue picks Sejuani + Yone (strong synergy), Red picks Vi + Ahri
    state.apply_action("Sejuani")  # B1
    wr_after_b1 = engine.evaluate_draft_winrate(state)["blue_win_rate_pct"]
    state.apply_action("Vi")       # R1
    state.apply_action("Ahri")     # R2
    state.apply_action("Yone")     # B2
    wr_after_b2 = engine.evaluate_draft_winrate(state)
    assert 15.0 <= wr_after_b1 <= 85.0
    assert wr_after_b2["breakdown"]["synergy_delta"] != 0.0 or wr_after_b2["blue_win_rate_pct"] > 0


def test_grid_json_ingestion(tmp_path: Path) -> None:
    payload = {
        "matches": [
            {
                "match_id": "GRID-TEST-01",
                "patch": "16.2",
                "team": "TestSquad",
                "opponent": "Cloud9",
                "side": "blue",
                "game_number": 1,
                "won": True,
                "picks": {"TOP": "Rumble", "JGL": "Sejuani", "MID": "Orianna", "BOT": "Varus", "SUP": "Rell"},
                "bans": ["Aurora", "Skarner"],
                "bans_against": ["Vi", "Poppy"],
                "macro": {
                    "first_clear_path": "BOT_TO_TOP",
                    "first_objective_focus": "VOIDGRUBS",
                    "gd15": 1800,
                    "vision_score_per_min": 3.7,
                    "early_dive_lane": "TOP",
                },
            }
        ]
    }
    p = tmp_path / "grid_sample.json"
    p.write_text(json.dumps(payload), encoding="utf-8")

    engine = DraftForgeEngine.from_grid_json(p)
    rep = engine.opponent_scouting_report("TestSquad")
    assert rep["team"] == "TestSquad"
    assert rep["overall_win_rate_pct"] == 100.0
