# C9 DraftForge — LoL Macro Scouting & Fearless Draft Intelligence System

Built for the **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026** (Category 2: *League of Legends Macro Scouting & Draft Management System*).

- **Live Coach Draft Room Demo (Zero-Install):** https://ontechnologyco.github.io/c9-draftforge-lol/
- **Public Repository:** https://github.com/OnTechnologyCo/c9-draftforge-lol
- **License:** MIT (`LICENSE`)

![C9 DraftForge Coach Draft Room](docs/preview.png)

## Problem & Coaching Value
In modern **Bo3 / Bo5 Fearless Draft**, champions picked in earlier games are permanently locked out for the remainder of the series. Traditional draft tools evaluate single-game drafts in isolation and miss the biggest competitive edge: **champion-pool pinch points in Games 2–5** and **repeatable early-game macro scripts** (jungle clear pathing -> 6:00 Voidgrubs / Dragon priority).

**C9 DraftForge** gives Cloud9 coaching staff a unified, real-time decision engine:
1. **Bo3/Bo5 Fearless Series State Machine (`draftforge/models.py`)**: Enforces the full 20-step tournament pick/ban order (`BB1..R5`) and automatically locks prior-game champions across Games 1–5.
2. **Official GRID `.jsonl` / `.jsonl.zst` Streaming & Telemetry (`draftforge/grid_stream.py`, `draftforge/engine.py`)**: Streams official Cloud9 x GRID LoL series feeds (`lol/events_{seriesId}_grid.jsonl.zst`) via `STL_DATA_DIR` without bundling proprietary data, extracts Fearless locked champions, team picks/bans/wins/objectives, and `includesFullState` validity flags, detects **Game 1 vs Game 2+ Fearless win-rate drop-off**, and generates data-backed **"How to Win"** counter-strategy briefs.
3. **Live Win-Rate Impact, Role Pinch-Analysis & Coach Brief Exporter (`draftforge/engine.py`, `draftforge/api.py`)**: Evaluates real-time Blue vs Red win probability from patch baselines, champion synergies, direct counter edges, AD/AP/engage composition balance, and opponent comfort—ranking Top-K next bans/picks, quantifying per-role Fearless champion-pool pinch severity (`CRITICAL` / `ELEVATED` / `STABLE`), and exporting a ready-to-share **Pre-Match Coach Brief (`.md`)**.
4. **Interactive Coach Draft Room (`docs/index.html`)**: Dual-mode UI that runs against the live FastAPI backend locally (`uvicorn draftforge.api:app`) and works standalone on GitHub Pages for 1-click judge testing—including an in-browser **GRID `.jsonl` Stream Parser** with **Load Synthetic Bo5 Feed**, file upload (`.json` / `.jsonl`), 1-click **Sync Locks → Draft**, and 1-click **Export Brief (.md)** (downloads Markdown + copies to clipboard).

### 1-Click Judge Demo (Live GitHub Pages)
1. Open https://ontechnologyco.github.io/c9-draftforge-lol/
2. In the **GRID `.jsonl` Stream Parser** card, click **Load Synthetic Bo5 Feed** to parse a 2-game Cloud9 vs Team Liquid GRID event stream (extracting picks, wins, and Dragon/Baron/Herald objectives).
3. Click **Sync Locks → Draft** to auto-lock all Game 1–2 Fearless champions and jump directly into Game 3 draft recommendations.
4. Click **Export Brief (.md)** in the header to generate, download, and copy a structured Pre-Match Fearless Coach Brief (including role pinch severity and priority target bans).

## Quick Start

### 1. Run Test Suite (13/13 Passing)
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
- `GET /api/scouting/{team_name}/brief` — Structured Pre-Match Coach Brief (`format=markdown|json`) combining scouting, Fearless role pinch-analysis, and priority target bans.
- `POST /api/series/pinch-analysis` — Quantifies per-role Fearless comfort-pool exhaustion (`CRITICAL` / `ELEVATED` / `STABLE`) and recommends target bans under current locks/bans.
- `POST /api/draft/evaluate` — Live Blue/Red win-rate projection, factor breakdown, and Top-K next recommendations.
- `POST /api/draft/step` — Apply a pick/ban or advance to the next Fearless game with strict lock validation.
- `POST /api/grid/upload` — Dynamically ingest GRID-compatible JSON match telemetry.
- `POST /api/grid/jsonl` — Stream-parse official Cloud9 x GRID LoL JSONL event envelopes into Fearless locked champions, team picks/bans, objectives, and validity summary.

## Official GRID Dataset Integration (`STL_DATA_DIR`)
Per the hackathon data license, no official GRID `.jsonl.zst` files are committed to this repository. Point `STL_DATA_DIR` to your local clone of `stl-hackathon-2026-grid-starter` (defaults to `../stl-hackathon-2026-grid-starter`):
```python
from draftforge.grid_stream import parse_grid_series_stream, resolve_stl_data_dir

grid_dir = resolve_stl_data_dir()
summary = parse_grid_series_stream(grid_dir / "lol" / "events_<seriesId>_grid.jsonl.zst")
print(summary.fearless_locked_champions, summary.team_objectives)
```
