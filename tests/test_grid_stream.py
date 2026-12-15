"""Tests for official GRID JSONL streaming parser (synthetic fixtures only)."""

from __future__ import annotations

import json
from pathlib import Path

from draftforge.grid_stream import parse_grid_series_stream


def test_parse_grid_series_stream_extracts_fearless_locks_and_objectives(tmp_path: Path) -> None:
    feed = tmp_path / "events_9999999_grid.jsonl"
    envelopes = [
        {
            "id": "env-1",
            "seriesId": "9999999",
            "sequenceNumber": 1,
            "occurredAt": "2026-06-01T10:00:00Z",
            "events": [
                {
                    "id": "ev-1",
                    "type": "team-banned-character",
                    "actor": {"type": "team", "id": "t1", "state": {"name": "Cloud9"}},
                    "action": "banned",
                    "target": {"type": "character", "id": "c1", "state": {"name": "Azir"}},
                    "includesFullState": False,
                },
                {
                    "id": "ev-2",
                    "type": "team-picked-character",
                    "actor": {"type": "team", "id": "t1", "state": {"name": "Cloud9"}},
                    "action": "picked",
                    "target": {"type": "character", "id": "c2", "state": {"name": "Orianna"}},
                    "includesFullState": False,
                },
                {
                    "id": "ev-3",
                    "type": "team-picked-character",
                    "actor": {"type": "team", "id": "t2", "state": {"name": "FlyQuest"}},
                    "action": "picked",
                    "target": {"type": "character", "id": "c3", "state": {"name": "Sejuani"}},
                    "includesFullState": False,
                },
            ],
        },
        {
            "id": "env-2",
            "seriesId": "9999999",
            "sequenceNumber": 2,
            "occurredAt": "2026-06-01T10:25:00Z",
            "events": [
                {
                    "id": "ev-4",
                    "type": "team-killed-drake",
                    "actor": {"type": "team", "id": "t1", "state": {"name": "Cloud9"}},
                    "action": "killed",
                    "target": {"type": "drake", "id": "d1"},
                    "includesFullState": False,
                },
                {
                    "id": "ev-5",
                    "type": "team-won-game",
                    "actor": {"type": "team", "id": "t1", "state": {"name": "Cloud9"}},
                    "action": "won",
                    "target": {"type": "game", "id": "g1"},
                    "includesFullState": True,
                    "seriesState": {"valid": True, "games": [{"id": "g1"}]},
                },
            ],
        },
    ]
    feed.write_text("\n".join(json.dumps(e) for e in envelopes) + "\n", encoding="utf-8")

    summary = parse_grid_series_stream(feed)
    assert summary.series_id == "9999999"
    assert summary.sessions == 1
    assert summary.valid is True
    assert summary.games_seen == 1
    assert summary.fearless_locked_champions == ["Orianna", "Sejuani"]
    assert summary.team_picks["Cloud9"] == ["Orianna"]
    assert summary.team_bans["Cloud9"] == ["Azir"]
    assert summary.team_wins["Cloud9"] == 1
    assert summary.team_objectives["Cloud9"]["drake"] == 1
    assert summary.event_count == 5
