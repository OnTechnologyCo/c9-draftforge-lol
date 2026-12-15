"""Realistic 2026 Pro LoL champion meta, synergy/counter matrices, and GRID-compatible match dataset."""
from __future__ import annotations

from typing import Dict, List, Tuple
from .models import ChampionProfile, MacroTelemetry, MatchRecord

CHAMPION_POOL: Dict[str, ChampionProfile] = {
    # TOP
    "KSante": ChampionProfile("KSante", ("TOP",), "TANK", 0.58, 0.80, 0.82, 0.515, ("frontline", "disruptor")),
    "Rumble": ChampionProfile("Rumble", ("TOP", "MID"), "AP", 0.88, 0.72, 0.78, 0.528, ("aoe", "grub_prio", "flex")),
    "Renekton": ChampionProfile("Renekton", ("TOP",), "AD", 0.86, 0.48, 0.74, 0.505, ("dive", "early_prio")),
    "Gnar": ChampionProfile("Gnar", ("TOP",), "AD", 0.68, 0.78, 0.85, 0.512, ("frontline", "teamfight")),
    "Ambessa": ChampionProfile("Ambessa", ("TOP",), "AD", 0.74, 0.79, 0.76, 0.522, ("dive", "skirmish")),
    "Jax": ChampionProfile("Jax", ("TOP",), "MIXED", 0.60, 0.88, 0.65, 0.510, ("sidelane", "scaling")),
    "Ornn": ChampionProfile("Ornn", ("TOP",), "TANK", 0.45, 0.90, 0.92, 0.514, ("frontline", "scaling")),
    "Jayce": ChampionProfile("Jayce", ("TOP", "MID"), "AD", 0.85, 0.62, 0.30, 0.504, ("poke", "flex")),
    # JGL
    "Sejuani": ChampionProfile("Sejuani", ("JGL",), "TANK", 0.66, 0.76, 0.90, 0.526, ("frontline", "engage", "melee_synergy")),
    "Vi": ChampionProfile("Vi", ("JGL",), "AD", 0.76, 0.65, 0.92, 0.518, ("pick", "dive")),
    "Maokai": ChampionProfile("Maokai", ("JGL", "SUP"), "TANK", 0.62, 0.80, 0.88, 0.520, ("vision", "objective", "flex")),
    "Viego": ChampionProfile("Viego", ("JGL",), "AD", 0.70, 0.78, 0.62, 0.516, ("reset", "skirmish")),
    "Skarner": ChampionProfile("Skarner", ("JGL",), "TANK", 0.72, 0.82, 0.88, 0.530, ("frontline", "objective")),
    "XinZhao": ChampionProfile("XinZhao", ("JGL",), "AD", 0.84, 0.54, 0.76, 0.512, ("grub_prio", "dive")),
    "Nocturne": ChampionProfile("Nocturne", ("JGL",), "AD", 0.74, 0.62, 0.84, 0.509, ("global", "pick")),
    "Zyra": ChampionProfile("Zyra", ("JGL",), "AP", 0.80, 0.74, 0.58, 0.515, ("fast_clear", "objective")),
    # MID
    "Azir": ChampionProfile("Azir", ("MID",), "AP", 0.62, 0.92, 0.80, 0.520, ("scaling", "dps")),
    "Orianna": ChampionProfile("Orianna", ("MID",), "AP", 0.74, 0.86, 0.82, 0.524, ("ball_delivery", "teamfight")),
    "Ahri": ChampionProfile("Ahri", ("MID",), "AP", 0.76, 0.68, 0.78, 0.516, ("pick", "mobility")),
    "Yone": ChampionProfile("Yone", ("MID", "TOP"), "AD", 0.60, 0.88, 0.82, 0.518, ("dive", "flex")),
    "Taliyah": ChampionProfile("Taliyah", ("MID", "JGL"), "AP", 0.72, 0.76, 0.68, 0.519, ("anti_dash", "roam", "flex")),
    "Aurora": ChampionProfile("Aurora", ("MID", "TOP"), "AP", 0.78, 0.80, 0.76, 0.525, ("teamfight", "flex")),
    "Corki": ChampionProfile("Corki", ("MID", "BOT"), "AD", 0.80, 0.78, 0.30, 0.511, ("poke", "flex")),
    "Sylas": ChampionProfile("Sylas", ("MID",), "AP", 0.66, 0.78, 0.74, 0.510, ("counter_ult", "skirmish")),
    # BOT
    "Varus": ChampionProfile("Varus", ("BOT",), "MIXED", 0.86, 0.66, 0.72, 0.522, ("lane_bully", "pick")),
    "Kalista": ChampionProfile("Kalista", ("BOT",), "AD", 0.92, 0.50, 0.76, 0.518, ("lane_bully", "objective")),
    "KaiSa": ChampionProfile("KaiSa", ("BOT",), "MIXED", 0.62, 0.88, 0.62, 0.521, ("dive_follow", "scaling")),
    "Ezreal": ChampionProfile("Ezreal", ("BOT",), "AD", 0.72, 0.76, 0.25, 0.508, ("weakside", "poke")),
    "Ashe": ChampionProfile("Ashe", ("BOT",), "AD", 0.84, 0.68, 0.86, 0.520, ("engage", "vision")),
    "Jhin": ChampionProfile("Jhin", ("BOT",), "AD", 0.76, 0.70, 0.74, 0.514, ("pick", "follow_up")),
    "Zeri": ChampionProfile("Zeri", ("BOT",), "AD", 0.52, 0.92, 0.45, 0.512, ("hypercarry", "scaling")),
    "CorkiBot": ChampionProfile("CorkiBot", ("BOT",), "AD", 0.78, 0.76, 0.30, 0.509, ("burst", "early_prio")),
    # SUP
    "Rell": ChampionProfile("Rell", ("SUP",), "TANK", 0.72, 0.78, 0.95, 0.525, ("engage", "frontline")),
    "Nautilus": ChampionProfile("Nautilus", ("SUP",), "TANK", 0.82, 0.62, 0.92, 0.517, ("pick", "dive")),
    "Rakan": ChampionProfile("Rakan", ("SUP",), "TANK", 0.68, 0.82, 0.90, 0.521, ("engage", "mobility")),
    "Alistar": ChampionProfile("Alistar", ("SUP",), "TANK", 0.66, 0.78, 0.88, 0.515, ("engage", "peel")),
    "Renata": ChampionProfile("Renata", ("SUP",), "AP", 0.74, 0.84, 0.64, 0.519, ("anti_engage", "lane_bully")),
    "Poppy": ChampionProfile("Poppy", ("SUP", "JGL", "TOP"), "TANK", 0.78, 0.72, 0.76, 0.523, ("anti_dash", "flex")),
    "Braum": ChampionProfile("Braum", ("SUP",), "TANK", 0.60, 0.76, 0.68, 0.512, ("peel", "melee_synergy")),
    "Leona": ChampionProfile("Leona", ("SUP",), "TANK", 0.78, 0.68, 0.92, 0.516, ("engage", "dive")),
}

# Positive synergy pairs (weight in winrate percentage points)
SYNERGY_PAIRS: Dict[Tuple[str, str], float] = {
    ("Sejuani", "Yone"): 2.6,
    ("Sejuani", "Renekton"): 2.4,
    ("Sejuani", "Jax"): 2.1,
    ("Vi", "Ahri"): 2.8,
    ("Vi", "Orianna"): 2.5,
    ("Nocturne", "Orianna"): 2.9,
    ("Kalista", "Renata"): 2.7,
    ("Kalista", "Nautilus"): 2.3,
    ("KaiSa", "Nautilus"): 2.5,
    ("KaiSa", "Rell"): 2.4,
    ("Rumble", "Skarner"): 2.6,
    ("Rumble", "Rell"): 2.5,
    ("Ashe", "Braum"): 2.0,
    ("Jhin", "Leona"): 2.1,
    ("Aurora", "Skarner"): 2.4,
    ("Azir", "Rell"): 2.2,
}

# Direct counter edges: (counter_champ, target_champ) -> WR advantage in percentage points
COUNTER_EDGES: Dict[Tuple[str, str], float] = {
    ("Poppy", "Vi"): 3.2,
    ("Poppy", "Rakan"): 2.8,
    ("Poppy", "Sejuani"): 2.3,
    ("Taliyah", "Vi"): 2.6,
    ("Taliyah", "Ahri"): 2.1,
    ("Taliyah", "Kalista"): 2.4,
    ("Renata", "Rell"): 2.5,
    ("Renata", "Leona"): 2.4,
    ("Braum", "Nautilus"): 2.1,
    ("Braum", "Ornn"): 2.4,
    ("Rumble", "KSante"): 2.5,
    ("Gnar", "KSante"): 1.9,
    ("Sylas", "Maokai"): 2.3,
    ("Sylas", "Rell"): 2.0,
    ("Ambessa", "Rumble"): 2.2,
    ("Skarner", "Viego"): 2.0,
}


def get_sample_matches() -> List[MatchRecord]:
    """Curated 2026 pro tournament series records (GRID-compatible structure) for immediate coaching analysis."""
    return [
        # Opponent: Team Liquid (TL) — heavy Sejuani/Skarner Game 1 priority, BOT_TO_TOP Voidgrub setup
        MatchRecord(
            "GRID-2026-LCS-001-G1", "16.2", "Team Liquid", "Cloud9", "blue", 1, True,
            {"TOP": "KSante", "JGL": "Sejuani", "MID": "Orianna", "BOT": "Varus", "SUP": "Rell"},
            ("Rumble", "Aurora", "Vi", "Kalista", "Poppy"),
            ("Skarner", "Azir", "Ashe", "Renata", "Gnar"),
            MacroTelemetry("BOT_TO_TOP", "VOIDGRUBS", 2100, 3.8, "TOP", "blue"),
        ),
        MatchRecord(
            "GRID-2026-LCS-001-G2", "16.2", "Team Liquid", "Cloud9", "red", 2, False,
            {"TOP": "Renekton", "JGL": "Maokai", "MID": "Ahri", "BOT": "Ezreal", "SUP": "Leona"},
            ("Rumble", "Skarner", "Aurora", "Kalista", "Rell"),
            ("Sejuani", "Orianna", "Varus", "Poppy", "Taliyah"),
            MacroTelemetry("TOP_TO_BOT", "DRAGON", -1450, 3.1, "BOT", "red"),
        ),
        MatchRecord(
            "GRID-2026-LCS-001-G3", "16.2", "Team Liquid", "Cloud9", "blue", 3, False,
            {"TOP": "Ornn", "JGL": "XinZhao", "MID": "Taliyah", "BOT": "Jhin", "SUP": "Nautilus"},
            ("Rumble", "Aurora", "Viego", "KaiSa", "Rakan"),
            ("Sejuani", "Skarner", "Azir", "Ashe", "Poppy"),
            MacroTelemetry("BOT_TO_TOP", "VOIDGRUBS", -900, 3.3, "TOP", "blue"),
        ),
        MatchRecord(
            "GRID-2026-LCS-004-G1", "16.2", "Team Liquid", "FlyQuest", "blue", 1, True,
            {"TOP": "Gnar", "JGL": "Sejuani", "MID": "Yone", "BOT": "Ashe", "SUP": "Braum"},
            ("Aurora", "Skarner", "Rumble", "Kalista", "Poppy"),
            ("Orianna", "Varus", "Rell", "Vi", "Azir"),
            MacroTelemetry("BOT_TO_TOP", "VOIDGRUBS", 2850, 4.0, "TOP", "blue"),
        ),
        MatchRecord(
            "GRID-2026-LCS-004-G2", "16.2", "Team Liquid", "FlyQuest", "red", 2, True,
            {"TOP": "KSante", "JGL": "Skarner", "MID": "Orianna", "BOT": "Varus", "SUP": "Rakan"},
            ("Rumble", "Aurora", "Vi", "Kalista", "Renata"),
            ("Sejuani", "Yone", "Ashe", "Rell", "Taliyah"),
            MacroTelemetry("BOT_TO_TOP", "VOIDGRUBS", 1600, 3.7, "TOP", "red"),
        ),
        MatchRecord(
            "GRID-2026-LCS-004-G3", "16.2", "Team Liquid", "FlyQuest", "red", 3, False,
            {"TOP": "Ambessa", "JGL": "Viego", "MID": "Sylas", "BOT": "KaiSa", "SUP": "Alistar"},
            ("Aurora", "Rumble", "Azir", "Kalista", "Poppy"),
            ("Sejuani", "Skarner", "Maokai", "Varus", "Rell"),
            MacroTelemetry("TOP_TO_BOT", "DRAGON", -2300, 2.9, "BOT", "red"),
        ),
        MatchRecord(
            "GRID-2026-LCS-009-G1", "16.2", "Team Liquid", "100 Thieves", "blue", 1, True,
            {"TOP": "Renekton", "JGL": "Sejuani", "MID": "Azir", "BOT": "Varus", "SUP": "Rell"},
            ("Aurora", "Rumble", "Skarner", "Vi", "Poppy"),
            ("Orianna", "Ashe", "Kalista", "Maokai", "Gnar"),
            MacroTelemetry("BOT_TO_TOP", "VOIDGRUBS", 3100, 4.1, "TOP", "blue"),
        ),
        MatchRecord(
            "GRID-2026-LCS-009-G2", "16.2", "Team Liquid", "100 Thieves", "red", 2, False,
            {"TOP": "Jax", "JGL": "Nocturne", "MID": "Ahri", "BOT": "Ezreal", "SUP": "Renata"},
            ("Rumble", "Aurora", "Skarner", "Kalista", "Rell"),
            ("Sejuani", "Maokai", "Orianna", "Varus", "Vi"),
            MacroTelemetry("TOP_TO_BOT", "DRAGON", -1800, 3.0, "NONE", "red"),
        ),
        # Opponent: FlyQuest (FLY) — creative flex picks (Rumble/Poppy/Taliyah), strong Game 3+ Fearless depth
        MatchRecord(
            "GRID-2026-LCS-012-G1", "16.2", "FlyQuest", "Cloud9", "blue", 1, True,
            {"TOP": "Rumble", "JGL": "Vi", "MID": "Ahri", "BOT": "Kalista", "SUP": "Renata"},
            ("Skarner", "Aurora", "Sejuani", "Azir", "Rell"),
            ("Poppy", "Taliyah", "Orianna", "Varus", "KSante"),
            MacroTelemetry("TOP_TO_BOT", "DRAGON", 1950, 3.9, "BOT", "blue"),
        ),
        MatchRecord(
            "GRID-2026-LCS-012-G2", "16.2", "FlyQuest", "Cloud9", "red", 2, True,
            {"TOP": "Ambessa", "JGL": "Zyra", "MID": "Taliyah", "BOT": "Ashe", "SUP": "Poppy"},
            ("Skarner", "Aurora", "Sejuani", "Varus", "Nautilus"),
            ("Rumble", "Vi", "Kalista", "Renata", "Orianna"),
            MacroTelemetry("INVADE", "VOIDGRUBS", 1400, 3.8, "MID", "red"),
        ),
        MatchRecord(
            "GRID-2026-LCS-012-G3", "16.2", "FlyQuest", "Cloud9", "red", 3, False,
            {"TOP": "Jayce", "JGL": "Viego", "MID": "Corki", "BOT": "KaiSa", "SUP": "Alistar"},
            ("Skarner", "Aurora", "Sejuani", "Rell", "Azir"),
            ("Rumble", "Poppy", "Taliyah", "Kalista", "Vi"),
            MacroTelemetry("BOT_TO_TOP", "VOIDGRUBS", -1100, 3.4, "TOP", "red"),
        ),
    ]
