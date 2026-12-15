# C9 DraftForge — LoL Macro Scouting & Fearless Draft Intelligence System

Built for the **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026** (Category 2: *League of Legends Macro Scouting & Draft Management System*).

- **Live Coach Draft Room Demo (Zero-Install):** https://ontechnologyco.github.io/c9-draftforge-lol/
- **Public Repository:** https://github.com/OnTechnologyCo/c9-draftforge-lol

## Problem & Coaching Value
In modern **Bo3 / Bo5 Fearless Draft**, champions picked in earlier games are permanently locked out for the remainder of the series. Traditional draft tools evaluate single-game drafts in isolation and miss the biggest competitive edge: **champion-pool pinch points in Games 2–5** and **repeatable early-game macro scripts** (jungle clear pathing -> 6:00 Voidgrubs / Dragon priority).

**C9 DraftForge** gives Cloud9 coaching staff a unified, real-time decision engine:
1. **Bo3/Bo5 Fearless Series State Machine (`draftforge/models.py`)**: Enforces the full 20-step tournament pick/ban order (`BB1..R5`) and automatically locks prior-game champions across Games 1–5.
2. **GRID-Compatible Telemetry & Scouting (`draftforge/engine.py`)**: Ingests GRID-format match JSON (`from_grid_json` / `POST /api/grid/upload`), detects **Game 1 vs Game 2+ Fearless win-rate drop-off**, aggregates jungle clear paths, objective shares, and GD@15, and generates data-backed **"How to Win"** counter-strategy briefs.
3. **Live Win-Rate Impact & Next-Action AI (`draftforge/api.py`)**: Evaluates real-time Blue vs Red win probability from patch baselines, champion synergies, direct counter edges, AD/AP/engage composition balance, and opponent comfort—ranking the Top-K next bans or picks with expected win-rate delta.
4. **Interactive Coach Draft Room (`docs/index.html`)**: Dual-mode UI that runs against the live FastAPI backend locally (`uvicorn draftforge.api:app`) and works standalone on GitHub Pages for 1-click judge testing.

## Quick Start

### 1. Run Test Suite
```bash
pip install -e ".[dev]"
pytest -q
```

### 2. Launch FastAPI Server + Coach Draft Room
```bash
uvicorn draftforge.api:app --reload --port 8000
```
Open `http://127.0.0.1:8000/` for the interactive Coach Draft Room, or `http://127.0.0.1:8000/docs` for Swagger API docs.

### 3. CLI Scouting Report
```bash
python -m draftforge.cli --opponent "Team Liquid"
```

## API Endpoints
- `GET /api/health` — Engine status, loaded match count, and available teams.
- `GET /api/meta` — 20-step draft sequence and 40-champion meta profile pool.
- `GET /api/scouting/{team_name}` — Opponent scouting report + `"How to Win"` counter-strategies.
- `POST /api/draft/evaluate` — Live Blue/Red win-rate projection, factor breakdown, and Top-K next recommendations.
- `POST /api/draft/step` — Apply a pick/ban or advance to the next Fearless game with strict lock validation.
- `POST /api/grid/upload` — Dynamically ingest GRID-compatible JSON match telemetry.
