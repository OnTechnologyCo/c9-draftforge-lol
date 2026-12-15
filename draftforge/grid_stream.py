"""Streaming parser for official Cloud9 x GRID LoL series event feeds.

Supports both plain `.jsonl` and zstd-compressed `.jsonl.zst` files matching the
Sky's The Limit 2026 GRID Data Starter contract (`{game}/events_{seriesId}_grid.jsonl.zst`).

Envelope keys:
    id, correlationId, occurredAt, seriesId, sequenceNumber, events[]
Event keys:
    id, type, actor, action, target, seriesState, seriesStateDelta, includesFullState
Invariant:
    type == f"{actor.type}-{action}-{target.type}"
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional, Set, TextIO


DEFAULT_STL_DATA_DIR = "../stl-hackathon-2026-grid-starter"


@dataclass
class GridSeriesSummary:
    """Aggregated draft, Fearless lock, and objective summary from a GRID series feed."""

    series_id: str
    sessions: int = 0
    valid: bool = True
    games_seen: int = 0
    fearless_locked_champions: List[str] = field(default_factory=list)
    team_picks: Dict[str, List[str]] = field(default_factory=dict)
    team_bans: Dict[str, List[str]] = field(default_factory=dict)
    team_wins: Dict[str, int] = field(default_factory=dict)
    team_objectives: Dict[str, Dict[str, int]] = field(default_factory=dict)
    event_count: int = 0


def resolve_stl_data_dir(override: Optional[str] = None) -> Path:
    """Resolve the local path to the external GRID starter repository."""
    raw = override or os.environ.get("STL_DATA_DIR", DEFAULT_STL_DATA_DIR)
    return Path(raw).expanduser().resolve()


def _open_stream(path: Path) -> TextIO:
    """Open a `.jsonl` or `.jsonl.zst` file for streaming UTF-8 line reading."""
    if path.suffix == ".zst":
        try:
            from compression import zstd  # type: ignore[import-not-found]  # Python 3.14+

            return zstd.open(path, "rt", encoding="utf-8")
        except ImportError:
            try:
                import zstandard  # type: ignore[import-not-found]

                return zstandard.open(path, "rt", encoding="utf-8")
            except ImportError as exc:
                raise RuntimeError(
                    "Reading .jsonl.zst requires Python 3.14+ (compression.zstd) or `pip install zstandard`."
                ) from exc
    return path.open("rt", encoding="utf-8")


def iter_grid_envelopes(path: Path) -> Iterator[dict]:
    """Stream JSONL envelopes one line at a time without loading the file into RAM."""
    with _open_stream(path) as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def _extract_name(obj: Optional[dict]) -> Optional[str]:
    if not isinstance(obj, dict):
        return None
    state = obj.get("state")
    if isinstance(state, dict) and state.get("name"):
        return str(state["name"])
    if obj.get("name"):
        return str(obj["name"])
    if obj.get("id"):
        return str(obj["id"])
    return None


def parse_grid_envelopes(envelopes: Iterable[dict], series_id: str = "inline") -> GridSeriesSummary:
    """Aggregate draft, Fearless lock, and objective telemetry from GRID envelope dicts."""
    summary = GridSeriesSummary(series_id=series_id)
    locked_set: Set[str] = set()
    seen_games: Set[str] = set()

    for envelope in envelopes:
        if envelope.get("seriesId"):
            summary.series_id = str(envelope["seriesId"])
        if envelope.get("sequenceNumber") == 1:
            summary.sessions += 1

        for event in envelope.get("events", []):
            summary.event_count += 1
            ev_type = str(event.get("type", ""))
            actor = event.get("actor") or {}
            target = event.get("target") or {}
            actor_name = _extract_name(actor) or "Unknown"
            target_name = _extract_name(target)

            if ev_type == "team-picked-character" and target_name:
                summary.team_picks.setdefault(actor_name, []).append(target_name)
                if target_name not in locked_set:
                    locked_set.add(target_name)
                    summary.fearless_locked_champions.append(target_name)
            elif ev_type == "team-banned-character" and target_name:
                summary.team_bans.setdefault(actor_name, []).append(target_name)
            elif ev_type == "team-won-game":
                summary.team_wins[actor_name] = summary.team_wins.get(actor_name, 0) + 1
            elif ev_type in {
                "team-killed-drake",
                "team-killed-baron",
                "team-killed-voidgrub",
                "team-destroyed-tower",
            }:
                obj_key = ev_type.split("-")[-1]
                team_objs = summary.team_objectives.setdefault(actor_name, {})
                team_objs[obj_key] = team_objs.get(obj_key, 0) + 1

            if event.get("includesFullState") and isinstance(event.get("seriesState"), dict):
                s_state = event["seriesState"]
                if "valid" in s_state:
                    summary.valid = bool(s_state["valid"])
                for game in s_state.get("games", []) or []:
                    gid = str(game.get("id", ""))
                    if gid:
                        seen_games.add(gid)

    summary.games_seen = len(seen_games)
    return summary


def parse_grid_jsonl_text(jsonl_text: str, series_id: str = "inline") -> GridSeriesSummary:
    """Parse raw newline-delimited GRID JSONL text into a GridSeriesSummary."""
    envelopes = [json.loads(line) for line in jsonl_text.splitlines() if line.strip()]
    return parse_grid_envelopes(envelopes, series_id=series_id)


def parse_grid_series_stream(path: Path | str) -> GridSeriesSummary:
    """Stream a GRID LoL `.jsonl` or `.jsonl.zst` series file and extract draft + macro summary."""
    file_path = Path(path)
    return parse_grid_envelopes(iter_grid_envelopes(file_path), series_id=file_path.stem)
