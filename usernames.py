"""CS2-flavored chatter username pool and color palette.

The advisor does not draw from this pool — it always renders as
config.ADVISOR_PREFIX with config.ADVISOR_COLOR.
"""

from __future__ import annotations

import random

USERNAME_POOL: tuple[str, ...] = (
    "RoundaboutGremlin",
    "ZoningSicko",
    "ChirpDestroyer",
    "cim_simp",
    "ProfDeathRay",
    "SimCity4Andy",
    "ParkingMinimum",
    "DespawnTruther",
    "BulldozeBaby",
    "GridLordTM",
    "CurveMommy",
    "TramOrDeath",
    "SewerWatch",
    "TaxHawk2008",
    "MarohnPilled",
    "JacobsHead",
    "CrematoriumNow",
    "TrafficCelsius",
    "BenchPlacer",
    "MilestoneMog",
    "highway_diet",
    "rezone_or_perish",
    "fifteenminute_andy",
    "asphalt_enjoyer",
    "BusRapidTransit",
    "CulDeSackEnemy",
    "deathcare_inc",
    "policy_brain",
    "induced_demand",
    "single_family_L",
)

CHATTER_COLORS: tuple[str, ...] = (
    "#FF6B6B",  # red
    "#FF9F1C",  # orange
    "#9BC53D",  # lime
    "#4ECDC4",  # teal
    "#1B98E0",  # blue
    "#9D4EDD",  # purple
    "#F25F5C",  # coral
    "#70C1B3",  # mint
    "#247BA0",  # steel
    "#D7263D",  # crimson
    "#E0BBE4",  # lilac
    "#06D6A0",  # spring
)


def random_username() -> str:
    base = random.choice(USERNAME_POOL)
    suffix = random.randint(1, 999)
    return f"{base}{suffix}"


def random_color() -> str:
    return random.choice(CHATTER_COLORS)
