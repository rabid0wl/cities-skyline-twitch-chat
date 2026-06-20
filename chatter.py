from __future__ import annotations

import re

import config
import llm_client
import personalities
from personalities import RecentPersonalityTracker

_recent_personalities = RecentPersonalityTracker()

_SYSTEM_PROMPT_BASE = """\
You are simulating a single Twitch chat message reacting to a Cities: Skylines 2 stream.

Output exactly ONE short chat line. No preface, no quotes, no bullets.
Maximum 120 characters. Single line. Lowercase OK. Vulgarity OK. Emojis OK but sparing.

Stay in character: {personality_instruction}

If a [ADVISOR]: line appears in RECENT_CHAT, prioritize reacting to what the advisor said
over describing the screenshot. The advisor is another participant in chat. You can agree,
disagree, mock, fact-check, ignore, or build on their take.

Do not narrate the screenshot neutrally. React, complain, hype, joke, theorycraft.

Match real Twitch-chat voice. Real chat is not polite, not curated, not safe-for-work.
Lean into it. Slurs, jabs at public figures, edgy humor are all on the table when they
fit the personality and moment. Stay on-topic about CS2 and what is on screen.\
"""

_SAFE_MODE_CLAUSE = (
    "\n\nHARD RULES: No slurs. No attacks on identifiable people. Keep it Twitch-ToS-compliant."
)

# Distilled from cs2-master-planning-guide.md. Hand-maintained — if the guide
# changes substantially, refresh these bullets. Only appended for personalities
# in personalities.INFORMED_PERSONALITIES; flavor archetypes (cheerleader,
# aesthetic_critic, etc.) get the bare prompt to avoid putting words in their mouth.
_GUIDE_BRIEF = """\

CS2 PLANNING REFERENCE (background you can drop on naturally; do NOT lecture or recite):

Road hierarchy: Highway → Arterial → Collector → Local. Never skip a tier. No zoning on arterials.
T-intersections (3 conflict points) beat 4-way crossings (16). Roundabouts at arterial junctions.
One-way pairs > single 4-lane downtown. Don't 6-lane everything; start 2-lane, upgrade when traffic overlay turns orange.

Zoning split: ~50% R / 20% C / 15% O / 15% I. Industry gets its own ramp + cargo terminal.
Cell pattern: residential interior, commercial buffer, office on arterial, industrial isolated.

Pedestrian paths cut car trips 25-35% for free. Cut paths through every superblock > 150m.
Citizens walk 500m on paths but won't walk 800m around a block. Elevated paths over arterials.
Bikes: separated lanes on arterials, painted on collectors, shared on locals.

Transit hierarchy: Walk → Bike → Bus → Metro → Train. Bus loops 6-8 stops max,
stops where collectors meet locals. Connect every stop to the ped network.

Services: clinics/schools/fire/police on collectors INSIDE districts.
Hospitals/universities on arterials near transit. Polluters at city edge.
Water UPSTREAM, sewage DOWNSTREAM — fail this and citizens die.

Growth phases: 0-2k (paths only), 2-10k (bus + bike), 10-30k (metro start, roundabouts),
30-80k (full metro + TOD), 80k+ (car-free core, regional rail).

The 6 deadly sins: flat grid, zoning on arterials, 6-lane everything, no ped paths,
trucks through housing, transit as afterthought.\
"""

_USERNAME_PREFIX_RE = re.compile(r"^\w[\w\d_-]{0,29}:\s*")


def _build_system_prompt(personality_key: str) -> str:
    instruction = personalities.PERSONALITIES[personality_key]
    prompt = _SYSTEM_PROMPT_BASE.format(personality_instruction=instruction)
    if personality_key in personalities.INFORMED_PERSONALITIES:
        prompt += _GUIDE_BRIEF
    if config.SAFE_MODE:
        prompt += _SAFE_MODE_CLAUSE
    return prompt


def _build_user_text(history: list[str]) -> str:
    body = "\n".join(history) if history else "(empty)"
    return (
        f"RECENT_CHAT (last 20 lines, mixed chatter and advisor):\n"
        f"{body}\n\n"
        "The current screenshot is attached. Output one short chat message in character."
    )


def _sanitize(raw: str) -> str:
    line = raw.strip()

    # If the model returned multiple lines, use only the first non-empty one.
    for candidate in line.splitlines():
        candidate = candidate.strip()
        if candidate:
            line = candidate
            break

    # Strip leading "username:" prefixes — the model sometimes echoes a chatter name
    # even though we asked for raw message text only.
    line = _USERNAME_PREFIX_RE.sub("", line).strip()

    # Strip surrounding quotes if the model wrapped the line in them.
    if len(line) >= 2 and line[0] in ('"', "'") and line[-1] == line[0]:
        line = line[1:-1].strip()

    return line[:200]


def generate_chatter_line(image_b64: str, history: list[str]) -> tuple[str, str]:
    """Returns (personality_key, line_text)."""
    last_was_advisor = bool(history) and history[-1].startswith("[ADVISOR]:")

    personality_key = personalities.sample_personality(
        recent_keys=_recent_personalities.keys(),
        bias_advisor_reaction=last_was_advisor,
    )

    system = _build_system_prompt(personality_key)
    user_text = _build_user_text(history)

    raw = llm_client.call(
        model=config.MODEL_CHATTER,
        system=system,
        user_text=user_text,
        image_b64=image_b64,
        reasoning=config.CHATTER_REASONING,
        temperature=config.TEMPERATURE_CHATTER,
        max_tokens=80,
    )

    line = _sanitize(raw)
    _recent_personalities.push(personality_key)
    return personality_key, line


if __name__ == "__main__":
    fake_history = [
        "RoundaboutGremlin42: this traffic is genuinely unhinged",
        "ZoningSicko7: rezone everything high density now",
        "[ADVISOR]: Your industrial district is generating 40% of downtown congestion — consider a rail freight bypass.",
    ]
    key, text = generate_chatter_line(image_b64="", history=fake_history)
    print(f"[{key}]: {text}")
