"""FastAPI backend for C9 DraftForge — Pro LoL Macro Scouting & Fearless Draft System."""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field

from .engine import DraftForgeEngine
from .grid_stream import parse_grid_jsonl_text
from .models import FearlessSeriesState, MacroTelemetry, MatchRecord, STANDARD_DRAFT_SEQUENCE
from .sample_data import CHAMPION_POOL, COUNTER_EDGES, SYNERGY_PAIRS, get_sample_matches

DOCS_INDEX = Path(__file__).resolve().parent.parent / "docs" / "index.html"

APP_VERSION = "0.5.0"

app = FastAPI(
    title="C9 DraftForge API",
    version=APP_VERSION,
    description="League of Legends Macro Scouting & Bo3/Bo5 Fearless Draft Intelligence Engine for Cloud9 x JetBrains Hackathon.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mutable engine instance initialized with curated 2026 GRID-compatible tournament dataset
_engine = DraftForgeEngine(get_sample_matches())


class DraftStatePayload(BaseModel):
    blue_team: str = "Cloud9"
    red_team: str = "Team Liquid"
    best_of: Literal[3, 5] = 5
    current_game: int = Field(default=1, ge=1, le=5)
    prior_games_picks: Dict[int, List[str]] = Field(default_factory=dict)
    blue_bans: List[str] = Field(default_factory=list)
    red_bans: List[str] = Field(default_factory=list)
    blue_picks: List[str] = Field(default_factory=list)
    red_picks: List[str] = Field(default_factory=list)
    top_k: int = Field(default=5, ge=1, le=15)


class DraftStepPayload(DraftStatePayload):
    champion: Optional[str] = None
    advance_game: bool = False


class GridUploadPayload(BaseModel):
    matches: List[Dict[str, Any]]
    replace: bool = False


class GridJsonlPayload(BaseModel):
    jsonl: str
    series_id: str = "inline"


class PinchAnalysisPayload(BaseModel):
    team_name: str = "Team Liquid"
    fearless_locked: List[str] = Field(default_factory=list)
    current_bans: List[str] = Field(default_factory=list)


def _to_state(payload: DraftStatePayload) -> FearlessSeriesState:
    return FearlessSeriesState(
        blue_team=payload.blue_team,
        red_team=payload.red_team,
        best_of=payload.best_of,
        current_game=payload.current_game,
        prior_games_picks={int(k): list(v) for k, v in payload.prior_games_picks.items()},
        blue_bans=list(payload.blue_bans),
        red_bans=list(payload.red_bans),
        blue_picks=list(payload.blue_picks),
        red_picks=list(payload.red_picks),
    )


def _serialize_state(state: FearlessSeriesState) -> Dict[str, Any]:
    nxt = state.next_action
    return {
        "blue_team": state.blue_team,
        "red_team": state.red_team,
        "best_of": state.best_of,
        "current_game": state.current_game,
        "prior_games_picks": state.prior_games_picks,
        "blue_bans": state.blue_bans,
        "red_bans": state.red_bans,
        "blue_picks": state.blue_picks,
        "red_picks": state.red_picks,
        "fearless_locked": sorted(state.fearless_locked),
        "step_index": state.step_index,
        "next_action": {"side": nxt[0], "phase": nxt[1], "slot": nxt[2]} if nxt else None,
    }


@app.get("/", response_class=HTMLResponse)
def serve_coach_room() -> HTMLResponse:
    if DOCS_INDEX.exists():
        return HTMLResponse(content=DOCS_INDEX.read_text(encoding="utf-8"))
    return HTMLResponse(
        content="<h1>C9 DraftForge API</h1><p>Coach Draft Room UI not found. Visit <a href='/docs'>/docs</a>.</p>"
    )


@app.get("/api/health")
def health() -> Dict[str, Any]:
    teams = sorted({m.team for m in _engine.matches})
    return {
        "status": "ok",
        "service": "c9-draftforge",
        "version": APP_VERSION,
        "matches_loaded": len(_engine.matches),
        "teams_available": teams,
        "champions_count": len(CHAMPION_POOL),
    }


@app.get("/api/meta")
def meta() -> Dict[str, Any]:
    teams = sorted({m.team for m in _engine.matches})
    return {
        "teams": teams,
        "sequence": [{"side": s, "phase": p, "slot": slot} for s, p, slot in STANDARD_DRAFT_SEQUENCE],
        "champions": {name: asdict(prof) for name, prof in CHAMPION_POOL.items()},
        "synergy_count": len(SYNERGY_PAIRS),
        "counter_count": len(COUNTER_EDGES),
    }


@app.get("/api/scouting/{team_name}")
def scouting(team_name: str) -> Dict[str, Any]:
    try:
        report = _engine.opponent_scouting_report(team_name)
        insights = [asdict(i) for i in _engine.generate_how_to_win_insights(team_name)]
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "report": report,
        "how_to_win": insights,
    }


@app.post("/api/draft/evaluate")
def evaluate_draft(payload: DraftStatePayload) -> Dict[str, Any]:
    state = _to_state(payload)
    opp_side = "red" if state.blue_team.lower() == "cloud9" else "blue"
    evaluation = _engine.evaluate_draft_winrate(state, opponent_side=opp_side)
    recs = [asdict(r) for r in _engine.recommend_next_actions(state, top_k=payload.top_k)]
    return {
        "state": _serialize_state(state),
        "evaluation": evaluation,
        "recommendations": recs,
    }


@app.post("/api/draft/step")
def step_draft(payload: DraftStepPayload) -> Dict[str, Any]:
    state = _to_state(payload)
    try:
        if payload.advance_game:
            state.commit_game_and_advance()
            applied = {"event": "ADVANCE_GAME", "current_game": state.current_game}
        elif payload.champion:
            side, phase, slot = state.apply_action(payload.champion)
            applied = {"side": side, "phase": phase, "slot": slot, "champion": payload.champion}
        else:
            raise HTTPException(status_code=400, detail="Provide either 'champion' or 'advance_game=true'.")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    opp_side = "red" if state.blue_team.lower() == "cloud9" else "blue"
    evaluation = _engine.evaluate_draft_winrate(state, opponent_side=opp_side)
    recs = [asdict(r) for r in _engine.recommend_next_actions(state, top_k=payload.top_k)]
    return {
        "applied": applied,
        "state": _serialize_state(state),
        "evaluation": evaluation,
        "recommendations": recs,
    }


@app.post("/api/grid/upload")
def upload_grid_matches(payload: GridUploadPayload) -> Dict[str, Any]:
    global _engine
    parsed: List[MatchRecord] = []
    try:
        for item in payload.matches:
            m = item["macro"]
            parsed.append(
                MatchRecord(
                    match_id=item["match_id"],
                    patch=item.get("patch", "16.2"),
                    team=item["team"],
                    opponent=item["opponent"],
                    side=item["side"],
                    game_number=int(item["game_number"]),
                    won=bool(item["won"]),
                    picks=dict(item["picks"]),
                    bans=tuple(item.get("bans", [])),
                    bans_against=tuple(item.get("bans_against", [])),
                    macro=MacroTelemetry(
                        first_clear_path=m["first_clear_path"],
                        first_objective_focus=m["first_objective_focus"],
                        gd15=int(m["gd15"]),
                        vision_score_per_min=float(m["vision_score_per_min"]),
                        early_dive_lane=m["early_dive_lane"],
                        side=item["side"],
                    ),
                )
            )
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid GRID match payload: {exc}") from exc

    if payload.replace:
        _engine = DraftForgeEngine(parsed)
    else:
        _engine = DraftForgeEngine(list(_engine.matches) + parsed)

    return {
        "ingested": len(parsed),
        "total_matches": len(_engine.matches),
        "teams_available": sorted({m.team for m in _engine.matches}),
    }


@app.post("/api/grid/jsonl")
def parse_grid_jsonl_endpoint(payload: GridJsonlPayload) -> Dict[str, Any]:
    """Parse official Cloud9 x GRID LoL JSONL event envelopes into Fearless locks and objectives."""
    if not payload.jsonl.strip():
        raise HTTPException(status_code=400, detail="GRID JSONL payload is empty.")
    try:
        summary = parse_grid_jsonl_text(payload.jsonl, series_id=payload.series_id)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid GRID JSONL payload: {exc}") from exc
    return asdict(summary)


@app.post("/api/series/pinch-analysis")
def series_pinch_analysis(payload: PinchAnalysisPayload) -> Dict[str, Any]:
    """Analyze opponent per-role champion-pool pinch under active Fearless locks and bans."""
    try:
        return _engine.analyze_fearless_pinch(
            payload.team_name,
            fearless_locked=payload.fearless_locked,
            current_bans=payload.current_bans,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/scouting/{team_name}/brief")
def scouting_brief(
    team_name: str,
    fearless_locked: str = "",
    format: Literal["json", "markdown"] = "json",
) -> Any:
    """Export a pre-match Coach Scouting & Fearless Pinch Brief as JSON or raw Markdown."""
    locked_list = [c.strip() for c in fearless_locked.split(",") if c.strip()]
    try:
        md = _engine.render_coach_brief_markdown(team_name, fearless_locked=locked_list)
        pinch = _engine.analyze_fearless_pinch(team_name, fearless_locked=locked_list)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if format == "markdown":
        return PlainTextResponse(content=md, media_type="text/markdown; charset=utf-8")
    return {
        "team": pinch["team"],
        "most_pinched_role": pinch["most_pinched_role"],
        "recommended_pinch_bans": pinch["recommended_pinch_bans"],
        "markdown": md,
    }
