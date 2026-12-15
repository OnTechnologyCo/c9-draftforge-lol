"""Core scouting, Fearless Draft pool-pinch analyzer, and live win-rate impact engine."""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .models import (
    FearlessSeriesState,
    HowToWinInsight,
    MacroTelemetry,
    MatchRecord,
    Recommendation,
    Role,
)
from .sample_data import CHAMPION_POOL, COUNTER_EDGES, SYNERGY_PAIRS


def _synergy_score(team_picks: Sequence[str]) -> float:
    score = 0.0
    for i in range(len(team_picks)):
        for j in range(i + 1, len(team_picks)):
            a, b = team_picks[i], team_picks[j]
            score += SYNERGY_PAIRS.get((a, b), 0.0) + SYNERGY_PAIRS.get((b, a), 0.0)
    return score


def _counter_score(team_picks: Sequence[str], opp_picks: Sequence[str]) -> float:
    score = 0.0
    for a in team_picks:
        for b in opp_picks:
            score += COUNTER_EDGES.get((a, b), 0.0)
            score -= COUNTER_EDGES.get((b, a), 0.0)
    return score


def _comp_balance_bonus(team_picks: Sequence[str]) -> float:
    """Rewards balanced AD/AP mix, hard engage, and flex ambiguity."""
    if not team_picks:
        return 0.0
    profiles = [CHAMPION_POOL[c] for c in team_picks if c in CHAMPION_POOL]
    if not profiles:
        return 0.0
    dmg = {p.damage_type for p in profiles}
    bonus = 0.0
    if ("AD" in dmg or "MIXED" in dmg) and ("AP" in dmg or "MIXED" in dmg):
        bonus += 1.4
    if any(p.engage >= 0.85 for p in profiles):
        bonus += 1.2
    elif len(profiles) >= 4 and max(p.engage for p in profiles) < 0.65:
        bonus -= 2.2
    # Flex ambiguity bonus early in draft
    if len(profiles) <= 3:
        flex_count = sum(1 for p in profiles if len(p.roles) > 1)
        bonus += 0.6 * flex_count
    return bonus


class DraftForgeEngine:
    """Pro LoL Macro Scouting & Fearless Draft Intelligence Engine."""

    def __init__(self, matches: Sequence[MatchRecord]):
        self.matches: List[MatchRecord] = list(matches)

    @classmethod
    def from_grid_json(cls, path: Path) -> "DraftForgeEngine":
        """Ingest GRID-compatible series JSON file into DraftForgeEngine."""
        raw = json.loads(path.read_text(encoding="utf-8"))
        records: List[MatchRecord] = []
        for item in raw.get("matches", []):
            m = item["macro"]
            records.append(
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
        return cls(records)

    def team_matches(self, team_name: str) -> List[MatchRecord]:
        return [m for m in self.matches if m.team.lower() == team_name.lower()]

    def opponent_scouting_report(self, team_name: str) -> Dict[str, Any]:
        """Compute pick/ban tendencies, Game 1 vs Game 2+ Fearless drop-off, and macro bias."""
        t_matches = self.team_matches(team_name)
        if not t_matches:
            raise ValueError(f"No match records found for team '{team_name}'.")

        total = len(t_matches)
        wins = sum(1 for m in t_matches if m.won)
        g1 = [m for m in t_matches if m.game_number == 1]
        g2_plus = [m for m in t_matches if m.game_number >= 2]

        pick_counts: Counter[str] = Counter()
        pick_wins: Counter[str] = Counter()
        role_pools: Dict[Role, Counter[str]] = defaultdict(Counter)
        ban_against_counts: Counter[str] = Counter()
        g1_picks: Counter[str] = Counter()

        for m in t_matches:
            for role, champ in m.picks.items():
                pick_counts[champ] += 1
                role_pools[role][champ] += 1
                if m.won:
                    pick_wins[champ] += 1
                if m.game_number == 1:
                    g1_picks[champ] += 1
            for b in m.bans_against:
                ban_against_counts[b] += 1

        # Macro aggregation
        clear_paths = Counter(m.macro.first_clear_path for m in t_matches)
        obj_focus = Counter(m.macro.first_objective_focus for m in t_matches)
        avg_gd15 = round(sum(m.macro.gd15 for m in t_matches) / total, 1)
        avg_vspm = round(sum(m.macro.vision_score_per_min for m in t_matches) / total, 2)

        top_picks = [
            {
                "champion": c,
                "games": cnt,
                "pick_rate_pct": round(100.0 * cnt / total, 1),
                "win_rate_pct": round(100.0 * pick_wins[c] / cnt, 1),
            }
            for c, cnt in pick_counts.most_common(8)
        ]

        g1_wr = round(100.0 * sum(1 for m in g1 if m.won) / len(g1), 1) if g1 else None
        g2_wr = round(100.0 * sum(1 for m in g2_plus if m.won) / len(g2_plus), 1) if g2_plus else None

        return {
            "team": t_matches[0].team,
            "games_analyzed": total,
            "overall_win_rate_pct": round(100.0 * wins / total, 1),
            "game1_win_rate_pct": g1_wr,
            "fearless_game2_plus_win_rate_pct": g2_wr,
            "fearless_dropoff_pct": round((g1_wr - g2_wr), 1) if (g1_wr is not None and g2_wr is not None) else 0.0,
            "top_picks": top_picks,
            "most_banned_against": [
                {"champion": c, "count": cnt, "ban_rate_pct": round(100.0 * cnt / total, 1)}
                for c, cnt in ban_against_counts.most_common(6)
            ],
            "game1_signature_picks": [
                {"champion": c, "game1_pick_rate_pct": round(100.0 * cnt / max(1, len(g1)), 1)}
                for c, cnt in g1_picks.most_common(5)
            ],
            "macro_profile": {
                "primary_clear_path": clear_paths.most_common(1)[0][0],
                "clear_path_share_pct": round(100.0 * clear_paths.most_common(1)[0][1] / total, 1),
                "primary_objective": obj_focus.most_common(1)[0][0],
                "objective_share_pct": round(100.0 * obj_focus.most_common(1)[0][1] / total, 1),
                "avg_gd15": avg_gd15,
                "avg_vision_per_min": avg_vspm,
            },
            "role_champion_diversity": {r: len(cnt) for r, cnt in role_pools.items()},
        }

    def evaluate_draft_winrate(
        self,
        state: FearlessSeriesState,
        opponent_side: Optional[str] = "red",
    ) -> Dict[str, Any]:
        """Calculate live predicted Blue vs Red win-rate (%) based on current draft state."""
        # Slight historical pro Blue-side advantage (+1.5% baseline)
        logit_points = 1.5

        for c in state.blue_picks:
            if c in CHAMPION_POOL:
                logit_points += (CHAMPION_POOL[c].base_winrate - 0.50) * 100.0
        for c in state.red_picks:
            if c in CHAMPION_POOL:
                logit_points -= (CHAMPION_POOL[c].base_winrate - 0.50) * 100.0

        blue_syn = _synergy_score(state.blue_picks)
        red_syn = _synergy_score(state.red_picks)
        counter_net = _counter_score(state.blue_picks, state.red_picks)
        blue_bal = _comp_balance_bonus(state.blue_picks)
        red_bal = _comp_balance_bonus(state.red_picks)

        # Opponent comfort / Fearless pinch adjustment
        comfort_net = 0.0
        opp_team = state.red_team if opponent_side == "red" else state.blue_team
        opp_matches = self.team_matches(opp_team)
        if opp_matches:
            opp_champ_wr: Dict[str, float] = {}
            counts: Counter[str] = Counter()
            wins: Counter[str] = Counter()
            for m in opp_matches:
                for ch in m.picks.values():
                    counts[ch] += 1
                    if m.won:
                        wins[ch] += 1
            for ch, cnt in counts.items():
                opp_champ_wr[ch] = wins[ch] / cnt
            opp_picks = state.red_picks if opponent_side == "red" else state.blue_picks
            for ch in opp_picks:
                if ch in opp_champ_wr and counts[ch] >= 2:
                    delta = (opp_champ_wr[ch] - 0.50) * 6.0
                    comfort_net += (-delta if opponent_side == "red" else delta)

        total_points = logit_points + (blue_syn - red_syn) + counter_net + (blue_bal - red_bal) + comfort_net
        # Smooth logistic mapping so win-rate stays realistic (15% - 85%)
        blue_wr = 100.0 / (1.0 + math.exp(-total_points / 11.0))
        blue_wr = round(blue_wr, 1)

        return {
            "game_number": state.current_game,
            "step_index": state.step_index,
            "blue_team": state.blue_team,
            "red_team": state.red_team,
            "blue_win_rate_pct": blue_wr,
            "red_win_rate_pct": round(100.0 - blue_wr, 1),
            "fearless_locked_count": len(state.fearless_locked),
            "breakdown": {
                "synergy_delta": round(blue_syn - red_syn, 2),
                "counter_delta": round(counter_net, 2),
                "comp_balance_delta": round(blue_bal - red_bal, 2),
                "opponent_comfort_delta": round(comfort_net, 2),
            },
        }

    def recommend_next_actions(
        self,
        state: FearlessSeriesState,
        top_k: int = 5,
    ) -> List[Recommendation]:
        """Rank top-K optimal next bans or picks for the active side with live WR delta."""
        next_act = state.next_action
        if next_act is None:
            return []
        side, phase, _slot = next_act
        unavailable = state.current_game_unavailable
        candidates = [c for c in CHAMPION_POOL.keys() if c not in unavailable]
        baseline = self.evaluate_draft_winrate(state)["blue_win_rate_pct"]

        opp_team = state.red_team if side == "blue" else state.blue_team
        opp_matches = self.team_matches(opp_team)
        opp_pick_freq: Counter[str] = Counter()
        opp_win_freq: Counter[str] = Counter()
        for m in opp_matches:
            for ch in m.picks.values():
                opp_pick_freq[ch] += 1
                if m.won:
                    opp_win_freq[ch] += 1

        recs: List[Recommendation] = []
        for champ in candidates:
            if phase == "PICK":
                sim = FearlessSeriesState(
                    blue_team=state.blue_team,
                    red_team=state.red_team,
                    best_of=state.best_of,
                    current_game=state.current_game,
                    prior_games_picks=dict(state.prior_games_picks),
                    blue_bans=list(state.blue_bans),
                    red_bans=list(state.red_bans),
                    blue_picks=list(state.blue_picks),
                    red_picks=list(state.red_picks),
                )
                sim.apply_action(champ)
                proj_blue = self.evaluate_draft_winrate(sim)["blue_win_rate_pct"]
                delta = round(proj_blue - baseline, 2) if side == "blue" else round(baseline - proj_blue, 2)
                prof = CHAMPION_POOL[champ]
                flex_note = "Flex (" + "/".join(prof.roles) + ")" if len(prof.roles) > 1 else prof.roles[0]
                rationale = f"{flex_note} | Base {prof.base_winrate*100:.1f}% WR, Engage {prof.engage:.2f}, Early {prof.early_prio:.2f}"
                recs.append(Recommendation(champ, "PICK", delta, proj_blue, rationale))
            else:
                # For BAN phase: value = denying opponent's highest-comfort + high-meta threat
                freq = opp_pick_freq.get(champ, 0)
                wr = (opp_win_freq[champ] / freq) if freq else 0.5
                meta_threat = (CHAMPION_POOL[champ].base_winrate - 0.50) * 60.0
                comfort_threat = freq * (1.2 + max(0.0, wr - 0.45) * 3.0)
                # Extra value if banning pinches a shallow Fearless role pool
                pinch_bonus = 1.5 if (state.current_game >= 2 and freq >= 2) else 0.0
                ban_score = round(meta_threat + comfort_threat + pinch_bonus, 2)
                proj_blue = round(min(85.0, baseline + ban_score * 0.35), 1) if side == "blue" else round(max(15.0, baseline - ban_score * 0.35), 1)
                rationale = f"Denies {opp_team} comfort ({freq}g, {wr*100:.0f}% WR) + meta threat"
                recs.append(Recommendation(champ, "BAN", ban_score, proj_blue, rationale))

        recs.sort(key=lambda r: r.expected_wr_delta, reverse=True)
        return recs[:top_k]

    def generate_how_to_win_insights(self, opponent_team: str) -> List[HowToWinInsight]:
        """Synthesize data-backed 'How to Win' counter-strategies for Cloud9 coaches."""
        report = self.opponent_scouting_report(opponent_team)
        t_matches = self.team_matches(opponent_team)
        insights: List[HowToWinInsight] = []

        # 1. Fearless Draft Pinch Insight
        if report["fearless_dropoff_pct"] >= 10.0 and report["game1_signature_picks"]:
            sig = report["game1_signature_picks"][0]
            sig_champ = sig["champion"]
            g1_rate = sig["game1_pick_rate_pct"]
            drop = report["fearless_dropoff_pct"]
            insights.append(
                HowToWinInsight(
                    category="FEARLESS_PINCH",
                    headline=f"Pinch {opponent_team}'s Game 1 {sig_champ} comfort to trigger a -{drop:.1f}% Fearless drop-off",
                    evidence=(
                        f"{opponent_team} picks {sig_champ} in {g1_rate:.0f}% of Game 1 drafts "
                        f"(Game 1 WR {report['game1_win_rate_pct']}% vs Game 2+ Fearless WR {report['fearless_game2_plus_win_rate_pct']}%)."
                    ),
                    estimated_wr_swing=round(min(18.0, drop * 0.45), 1),
                    recommended_action=f"Ban {sig_champ} in Phase 1 (BB1/RB1) or force a Game 1 handshake then target their shallow backup jungle/mid pool in Game 2–3.",
                )
            )

        # 2. Macro Exploit Insight
        mp = report["macro_profile"]
        if mp["objective_share_pct"] >= 55.0:
            obj = mp["primary_objective"]
            clear = mp["primary_clear_path"]
            counter_action = (
                "Draft high-early-prio Top/Mid (Rumble, Renekton, Aurora) to contest 6:00 Voidgrubs and punish predictable BOT_TO_TOP pathing."
                if obj == "VOIDGRUBS"
                else "Draft strong bot-lane push (Varus/Kalista + Renata/Ashe) to deny early Drake stacking and cross-map Top plates."
            )
            insights.append(
                HowToWinInsight(
                    category="MACRO_EXPLOIT",
                    headline=f"Disrupt {opponent_team}'s {clear} -> {obj} script ({mp['objective_share_pct']:.0f}% frequency)",
                    evidence=(
                        f"Across {report['games_analyzed']} games, {opponent_team} paths {clear} "
                        f"({mp['clear_path_share_pct']:.0f}%) and prioritizes {obj} ({mp['objective_share_pct']:.0f}%), averaging {mp['avg_gd15']:+.0f} GD@15."
                    ),
                    estimated_wr_swing=4.2,
                    recommended_action=counter_action,
                )
            )

        # 3. High-Winrate Comfort Ban Priority
        for p in report["top_picks"]:
            if p["games"] >= 2 and p["win_rate_pct"] >= 66.0:
                insights.append(
                    HowToWinInsight(
                        category="BAN_PRIORITY",
                        headline=f"Must-answer comfort pick: {p['champion']} ({p['win_rate_pct']:.0f}% WR across {p['games']} games)",
                        evidence=f"{opponent_team} has {p['pick_rate_pct']:.0f}% presence on {p['champion']} with {p['win_rate_pct']:.0f}% win rate.",
                        estimated_wr_swing=3.5,
                        recommended_action=f"Either first-phase ban {p['champion']} or keep a direct counter (Poppy/Taliyah/Renata) open in Phase 2.",
                    )
                )
                break

        return insights

    def analyze_fearless_pinch(
        self,
        team_name: str,
        fearless_locked: Sequence[str] = (),
        current_bans: Sequence[str] = (),
    ) -> Dict[str, Any]:
        """Compute per-role champion-pool pinch severity under active Fearless locks and bans."""
        t_matches = self.team_matches(team_name)
        if not t_matches:
            raise ValueError(f"No match records found for team '{team_name}'.")

        removed = {c.strip().lower() for c in list(fearless_locked) + list(current_bans) if c and c.strip()}
        role_counts: Dict[str, Counter[str]] = {r: Counter() for r in ("TOP", "JGL", "MID", "BOT", "SUP")}
        role_wins: Dict[str, Counter[str]] = {r: Counter() for r in ("TOP", "JGL", "MID", "BOT", "SUP")}

        for m in t_matches:
            for role, champ in m.picks.items():
                if role in role_counts:
                    role_counts[role][champ] += 1
                    if m.won:
                        role_wins[role][champ] += 1

        roles_report: Dict[str, Dict[str, Any]] = {}
        pinch_candidates: List[Tuple[int, float, str, str]] = []

        for role in ("TOP", "JGL", "MID", "BOT", "SUP"):
            counts = role_counts[role]
            locked_hits: List[str] = []
            remaining: List[Dict[str, Any]] = []
            for champ, cnt in counts.most_common():
                wr = round(100.0 * role_wins[role][champ] / cnt, 1)
                if champ.lower() in removed:
                    locked_hits.append(champ)
                else:
                    remaining.append({"champion": champ, "games": cnt, "win_rate_pct": wr})

            remaining.sort(key=lambda x: (-x["games"], -x["win_rate_pct"], x["champion"]))
            rem_count = len(remaining)
            if rem_count <= 1:
                severity = "CRITICAL"
            elif rem_count == 2:
                severity = "ELEVATED"
            else:
                severity = "STABLE"

            target_ban = remaining[0]["champion"] if remaining and severity in ("CRITICAL", "ELEVATED") else None
            if remaining:
                sev_rank = 0 if severity == "CRITICAL" else (1 if severity == "ELEVATED" else 2)
                pinch_candidates.append((sev_rank, -remaining[0]["win_rate_pct"], role, remaining[0]["champion"]))

            roles_report[role] = {
                "total_comfort_picks": len(counts),
                "locked_or_banned": locked_hits,
                "remaining_comfort_count": rem_count,
                "remaining_comfort": remaining,
                "pinch_severity": severity,
                "target_ban_priority": target_ban,
            }

        pinch_candidates.sort()
        most_pinched_role = pinch_candidates[0][2] if pinch_candidates else "JGL"
        recommended_pinch_bans = [
            {"role": role, "champion": champ, "severity": roles_report[role]["pinch_severity"]}
            for _, _, role, champ in pinch_candidates[:3]
        ]

        return {
            "team": t_matches[0].team,
            "fearless_locked_count": len(set(c.strip() for c in fearless_locked if c and c.strip())),
            "current_bans_count": len(set(c.strip() for c in current_bans if c and c.strip())),
            "most_pinched_role": most_pinched_role,
            "recommended_pinch_bans": recommended_pinch_bans,
            "roles": roles_report,
        }

    def render_coach_brief_markdown(
        self,
        team_name: str,
        fearless_locked: Sequence[str] = (),
        current_bans: Sequence[str] = (),
    ) -> str:
        """Render a coach-ready Markdown scouting & Fearless pinch brief."""
        report = self.opponent_scouting_report(team_name)
        insights = self.generate_how_to_win_insights(team_name)
        pinch = self.analyze_fearless_pinch(team_name, fearless_locked=fearless_locked, current_bans=current_bans)
        mp = report["macro_profile"]

        lines = [
            f"# C9 DraftForge — Pre-Match Coach Brief vs {report['team']}",
            "",
            f"- **Games Analyzed:** {report['games_analyzed']} | **Overall WR:** {report['overall_win_rate_pct']}%",
            f"- **Game 1 WR:** {report['game1_win_rate_pct']}% | **Game 2+ Fearless WR:** {report['fearless_game2_plus_win_rate_pct']}% (**Drop-off:** -{report['fearless_dropoff_pct']}%)",
            f"- **Primary Macro Script:** `{mp['primary_clear_path']}` ({mp['clear_path_share_pct']}%) -> `{mp['primary_objective']}` ({mp['objective_share_pct']}%) | **Avg GD@15:** {mp['avg_gd15']:+.1f} | **VSPM:** {mp['avg_vision_per_min']}",
            "",
            "## Top Signature Picks",
            "| Champion | Games | Pick Rate | Win Rate |",
            "|---|---:|---:|---:|",
        ]
        for p in report["top_picks"][:5]:
            lines.append(f"| {p['champion']} | {p['games']} | {p['pick_rate_pct']}% | {p['win_rate_pct']}% |")

        lines.extend(["", "## How to Win — Counter Plan"])
        for idx, ins in enumerate(insights, 1):
            lines.append(f"{idx}. **[{ins.category}] {ins.headline}** (+{ins.estimated_wr_swing}% est. WR swing)")
            lines.append(f"   - Evidence: {ins.evidence}")
            lines.append(f"   - Action: {ins.recommended_action}")

        lines.extend(
            [
                "",
                f"## Fearless Role Pinch Analysis (Most Pinched: `{pinch['most_pinched_role']}`)",
                "| Role | Severity | Remaining Comfort Pool | Target Ban |",
                "|---|---|---|---|",
            ]
        )
        for role, info in pinch["roles"].items():
            rem_names = ", ".join(x["champion"] for x in info["remaining_comfort"][:4]) or "Exhausted"
            tban = info["target_ban_priority"] or "—"
            lines.append(f"| {role} | **{info['pinch_severity']}** | {rem_names} ({info['remaining_comfort_count']}) | {tban} |")

        return "\n".join(lines) + "\n"
