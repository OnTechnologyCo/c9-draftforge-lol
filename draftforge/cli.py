"""CLI entry point for C9 DraftForge coach briefings and Fearless Draft simulation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .engine import DraftForgeEngine
from .models import FearlessSeriesState
from .sample_data import get_sample_matches


def build_engine(grid_json: str | None) -> DraftForgeEngine:
    if grid_json:
        return DraftForgeEngine.from_grid_json(Path(grid_json))
    return DraftForgeEngine(get_sample_matches())


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="c9-draftforge",
        description="C9 DraftForge — LoL Macro Scouting & Fearless Draft Management System",
    )
    parser.add_argument("--opponent", default="Team Liquid", help="Opponent team name to scout")
    parser.add_argument("--grid-json", default=None, help="Optional path to GRID-compatible series JSON")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()

    engine = build_engine(args.grid_json)
    report = engine.opponent_scouting_report(args.opponent)
    insights = engine.generate_how_to_win_insights(args.opponent)

    # Sample Game 1 live draft preview
    state = FearlessSeriesState(blue_team="Cloud9", red_team=args.opponent, best_of=5, current_game=1)
    top_bans = engine.recommend_next_actions(state, top_k=5)

    if args.format == "json":
        payload = {
            "scouting_report": report,
            "how_to_win": [i.__dict__ for i in insights],
            "game1_blue_ban1_recommendations": [r.__dict__ for r in top_bans],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return

    print(f"# Cloud9 Pre-Match Scouting Brief vs {report['team']}")
    print(f"- Games Analyzed: {report['games_analyzed']} | Overall WR: {report['overall_win_rate_pct']}%")
    print(
        f"- Game 1 WR: {report['game1_win_rate_pct']}% -> Fearless Game 2+ WR: "
        f"{report['fearless_game2_plus_win_rate_pct']}% (Drop-off: {report['fearless_dropoff_pct']:+.1f}%)"
    )
    mp = report["macro_profile"]
    print(
        f"- Macro Signature: {mp['primary_clear_path']} ({mp['clear_path_share_pct']}%) -> "
        f"{mp['primary_objective']} ({mp['objective_share_pct']}%) | Avg GD@15: {mp['avg_gd15']:+.0f}"
    )
    print("\n## Data-Backed 'How to Win' Insights")
    for idx, ins in enumerate(insights, 1):
        print(f"{idx}. **[{ins.category}] {ins.headline}** (~{ins.estimated_wr_swing:+.1f}% WR swing)")
        print(f"   - Evidence: {ins.evidence}")
        print(f"   - Action: {ins.recommended_action}")

    print("\n## Recommended Game 1 Phase-1 Bans (Cloud9 Blue Side)")
    for r in top_bans:
        print(f"- **{r.champion}** (Score {r.expected_wr_delta:+.2f} | Proj Blue WR {r.projected_blue_wr}%): {r.rationale}")


if __name__ == "__main__":
    main()
