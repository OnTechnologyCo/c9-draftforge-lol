"""Data models for C9 DraftForge — League of Legends Macro Scouting & Fearless Draft System."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional

Side = Literal["blue", "red"]
Role = Literal["TOP", "JGL", "MID", "BOT", "SUP"]
PhaseType = Literal["BAN", "PICK"]

# Standard tournament 20-step pick/ban sequence (Blue/Red)
STANDARD_DRAFT_SEQUENCE: List[tuple[Side, PhaseType, str]] = [
    ("blue", "BAN", "BB1"),
    ("red", "BAN", "RB1"),
    ("blue", "BAN", "BB2"),
    ("red", "BAN", "RB2"),
    ("blue", "BAN", "BB3"),
    ("red", "BAN", "RB3"),
    ("blue", "PICK", "B1"),
    ("red", "PICK", "R1"),
    ("red", "PICK", "R2"),
    ("blue", "PICK", "B2"),
    ("blue", "PICK", "B3"),
    ("red", "PICK", "R3"),
    ("red", "BAN", "RB4"),
    ("blue", "BAN", "BB4"),
    ("red", "BAN", "RB5"),
    ("blue", "BAN", "BB5"),
    ("red", "PICK", "R4"),
    ("blue", "PICK", "B4"),
    ("blue", "PICK", "B5"),
    ("red", "PICK", "R5"),
]


@dataclass(frozen=True)
class ChampionProfile:
    name: str
    roles: tuple[Role, ...]
    damage_type: Literal["AD", "AP", "MIXED", "TANK"]
    early_prio: float       # 0.0 - 1.0 (lane & skirmish priority 0-14m)
    scaling: float          # 0.0 - 1.0 (late-game teamfight value)
    engage: float           # 0.0 - 1.0 (hard engage / pick potential)
    base_winrate: float     # 0.40 - 0.60 patch baseline
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class MacroTelemetry:
    """Supporting early-game macro context (compatible with GRID series telemetry)."""
    first_clear_path: Literal["BOT_TO_TOP", "TOP_TO_BOT", "INVADE", "FLEX"]
    first_objective_focus: Literal["VOIDGRUBS", "DRAGON", "HERALD", "SPLIT"]
    gd15: int                      # Gold difference at 15 min
    vision_score_per_min: float
    early_dive_lane: Literal["TOP", "MID", "BOT", "NONE"]
    side: Side


@dataclass(frozen=True)
class MatchRecord:
    match_id: str
    patch: str
    team: str
    opponent: str
    side: Side
    game_number: int               # 1..5 in Bo3/Bo5
    won: bool
    picks: Dict[Role, str]         # Role -> Champion name
    bans: tuple[str, ...]          # Bans made by this team
    bans_against: tuple[str, ...]  # Bans targeted at this team
    macro: MacroTelemetry


@dataclass
class FearlessSeriesState:
    """Tracks a Bo3 or Bo5 Fearless Draft series with shrinking champion pools."""
    blue_team: str
    red_team: str
    best_of: Literal[3, 5] = 5
    current_game: int = 1
    prior_games_picks: Dict[int, List[str]] = field(default_factory=dict)
    blue_bans: List[str] = field(default_factory=list)
    red_bans: List[str] = field(default_factory=list)
    blue_picks: List[str] = field(default_factory=list)
    red_picks: List[str] = field(default_factory=list)

    @property
    def fearless_locked(self) -> set[str]:
        """Champions already played in previous games of this series (unavailable in Fearless Draft)."""
        locked: set[str] = set()
        for g_num, champs in self.prior_games_picks.items():
            if g_num < self.current_game:
                locked.update(champs)
        return locked

    @property
    def current_game_unavailable(self) -> set[str]:
        return (
            self.fearless_locked
            | set(self.blue_bans)
            | set(self.red_bans)
            | set(self.blue_picks)
            | set(self.red_picks)
        )

    @property
    def step_index(self) -> int:
        return len(self.blue_bans) + len(self.red_bans) + len(self.blue_picks) + len(self.red_picks)

    @property
    def next_action(self) -> Optional[tuple[Side, PhaseType, str]]:
        idx = self.step_index
        if idx >= len(STANDARD_DRAFT_SEQUENCE):
            return None
        return STANDARD_DRAFT_SEQUENCE[idx]

    def apply_action(self, champion: str) -> tuple[Side, PhaseType, str]:
        action = self.next_action
        if action is None:
            raise ValueError("Draft is already complete (20/20 steps).")
        if champion in self.current_game_unavailable:
            if champion in self.fearless_locked:
                raise ValueError(f"{champion} is Fearless-locked from an earlier game in this series.")
            raise ValueError(f"{champion} is already banned or picked in Game {self.current_game}.")
        side, phase, slot = action
        if phase == "BAN":
            (self.blue_bans if side == "blue" else self.red_bans).append(champion)
        else:
            (self.blue_picks if side == "blue" else self.red_picks).append(champion)
        return action

    def commit_game_and_advance(self) -> None:
        """Lock all 10 picked champions into Fearless pool and advance to next game."""
        if self.current_game >= self.best_of:
            raise ValueError(f"Series already at final game (Game {self.best_of}).")
        self.prior_games_picks[self.current_game] = list(self.blue_picks) + list(self.red_picks)
        self.current_game += 1
        self.blue_bans.clear()
        self.red_bans.clear()
        self.blue_picks.clear()
        self.red_picks.clear()


@dataclass(frozen=True)
class Recommendation:
    champion: str
    action: PhaseType
    expected_wr_delta: float       # Percentage points (e.g. +3.8)
    projected_blue_wr: float       # 0 - 100
    rationale: str


@dataclass(frozen=True)
class HowToWinInsight:
    category: Literal["FEARLESS_PINCH", "BAN_PRIORITY", "MACRO_EXPLOIT", "FLEX_TRAP"]
    headline: str
    evidence: str
    estimated_wr_swing: float      # Percentage points
    recommended_action: str
