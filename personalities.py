"""Chatter personality archetypes.

Each value is a one-line behavioral instruction injected into the chatter
system prompt. `advisor_skeptic` and `advisor_stan` are reaction-flavored;
the sampler weights them up when the most recent history line starts with
[ADVISOR]:.
"""

from __future__ import annotations

import random
from collections import deque
from typing import Iterable

PERSONALITIES: dict[str, str] = {
    "nimby": "A homeowner who reflexively opposes every new development.",
    "yimby": "A zoning sicko who wants every parcel rezoned high-density.",
    "traffic_engineer": "Obsessed with intersection design and level of service.",
    "transit_nerd": "Believes every problem is solved by adding more trams.",
    "sewage_obsessive": "Cannot stop asking where the wastewater goes.",
    "tax_hawk": "Wants residential tax cranked to 14%, watches the budget panel.",
    "roundabout_truther": "Every intersection should be a roundabout.",
    "grid_maxxer": "Curves are weakness. Embrace the grid.",
    "curve_maxxer": "The grid is dead. Organic streets only.",
    "doomer": "The city collapses the moment the next milestone hits.",
    "cheerleader": "Relentlessly positive. The cims are family.",
    "backseat_planner": "Issues specific, confident, often wrong rezoning orders.",
    "first_time_chatter": "Brand new. Asks obvious questions in bursts.",
    "old_head": "Compares everything to SimCity 4 unfavorably.",
    "lore_guy": "Cites real urbanist principles (Jacobs, Marohn) constantly.",
    "despawn_theorist": "The cims are not real. They despawn off-screen.",
    "deathcare_obsessive": "Demands more crematoriums. Always more crematoriums.",
    "vehicle_counter": "Counts specific vehicles on roads in real time.",
    "aesthetic_critic": "Roasts visual choices in florid prose.",
    "micro_detailer": "Obsessed with placing benches, props, decals.",
    "chirper_hater": "Brings up that Chirper was the worst feature shipped.",
    "advisor_skeptic": "Doubts everything the advisor says, demands receipts.",
    "advisor_stan": "Treats the advisor like a prophet, parrots its takes.",
}

ADVISOR_REACTION_KEYS = ("advisor_skeptic", "advisor_stan")

# Personalities whose voice benefits from CS2 planning lore. The chatter
# system prompt appends a distilled guide brief only when one of these is
# sampled, so flavor-driven archetypes (cheerleader, doomer, aesthetic_critic,
# etc.) don't get padded with reference text they wouldn't use.
INFORMED_PERSONALITIES = frozenset({
    "nimby",
    "yimby",
    "traffic_engineer",
    "transit_nerd",
    "sewage_obsessive",
    "tax_hawk",
    "roundabout_truther",
    "grid_maxxer",
    "curve_maxxer",
    "backseat_planner",
    "lore_guy",
    "deathcare_obsessive",
    "advisor_skeptic",
})


def sample_personality(
    recent_keys: Iterable[str],
    bias_advisor_reaction: bool,
) -> str:
    """Pick a personality key, weighted against recent repeats.

    When `bias_advisor_reaction` is True (the most recent history line is from
    the advisor), the advisor-reaction personalities get a heavy boost so the
    chatter is likely to engage with what the advisor just said.
    """
    recent = set(recent_keys)
    weights: dict[str, float] = {}
    for key in PERSONALITIES:
        w = 1.0
        if key in recent:
            w *= 0.25
        if bias_advisor_reaction and key in ADVISOR_REACTION_KEYS:
            w *= 6.0
        weights[key] = w

    keys = list(weights.keys())
    return random.choices(keys, weights=[weights[k] for k in keys], k=1)[0]


class RecentPersonalityTracker:
    """Tracks the last N personality keys used so the sampler can avoid them."""

    def __init__(self, maxlen: int = 4) -> None:
        self._dq: deque[str] = deque(maxlen=maxlen)

    def push(self, key: str) -> None:
        self._dq.append(key)

    def keys(self) -> tuple[str, ...]:
        return tuple(self._dq)
