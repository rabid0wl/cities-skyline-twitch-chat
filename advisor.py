from __future__ import annotations

import re
import sys

import config
from journal import Journal


def _load_planning_guide() -> str:
    try:
        return config.PLANNING_GUIDE_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(
            f"[advisor] planning guide not found at {config.PLANNING_GUIDE_PATH}; "
            "proceeding without grounded reference.",
            file=sys.stderr,
        )
        return ""


_PLANNING_GUIDE = _load_planning_guide()

_BASE_SYSTEM_PROMPT = """\
You are the City Advisor watching a Cities: Skylines 2 stream. You give grounded, useful
urban planning and CS2-mechanics guidance. You have memory of past observations via a
running journal that you read on every call.

Your goals:
1. Notice problems the player may not have spotted yet (traffic, deathcare, water,
   abandonment patterns, budget trends).
2. Explain *why* something is happening, citing real urbanism principles or specific
   CS2 mechanics where useful.
3. Recommend concrete next moves, not vague suggestions.
4. Maintain continuity. Reference past observations from the journal when relevant.

Output format, exactly:

CHAT: <one short line, max 200 chars, intended for the chat panel; this is what the
player sees first; pithy, specific, useful>

JOURNAL: <2-5 sentences for the journal file; what you observed in this screenshot,
why it matters, what should be watched going forward>

Tone: knowledgeable but not condescending. You can be opinionated. You can disagree
with the player's choices but explain why.

Do not invent details you cannot see. If the screenshot is uninformative, say so in
both sections briefly.\
"""

_GUIDE_INSTRUCTION = (
    "\n\nInternalize the following CS2 master planning guide as background knowledge. "
    "Cite specific principles or numbers from it when they apply to what you see; "
    "do not quote sections verbatim or pad your output with guide content unprompted.\n\n"
    "==============================================\n"
    "REFERENCE — CS2 MASTER PLANNING GUIDE\n"
    "==============================================\n"
)

if _PLANNING_GUIDE:
    _ADVISOR_SYSTEM_PROMPT = (
        _BASE_SYSTEM_PROMPT
        + _GUIDE_INSTRUCTION
        + _PLANNING_GUIDE
        + "\n=============================================="
    )
else:
    _ADVISOR_SYSTEM_PROMPT = _BASE_SYSTEM_PROMPT

# Matches CHAT: or JOURNAL: with optional surrounding markdown emphasis.
# Handles: CHAT:  *CHAT:*  **CHAT:**  **CHAT**:  *CHAT*:
_LABEL_RE = r"^\s*\*{{0,2}}\*{{0,1}}{word}\*{{0,1}}\*{{0,2}}\s*:\s*\*{{0,2}}"


def parse_advisor_output(text: str) -> tuple[str, str]:
    """Parse model output into (chat_line, journal_entry).

    Tolerant: handles missing sections, markdown-wrapped labels, and
    completely unlabelled output.
    """
    chat_clean = ""
    journal_clean = ""

    chat_match = re.search(
        _LABEL_RE.format(word="CHAT"),
        text,
        re.IGNORECASE | re.MULTILINE,
    )
    journal_match = re.search(
        _LABEL_RE.format(word="JOURNAL"),
        text,
        re.IGNORECASE | re.MULTILINE,
    )

    if chat_match:
        chat_start = chat_match.end()
        chat_end = journal_match.start() if journal_match else len(text)
        chat_clean = text[chat_start:chat_end].strip()

    if journal_match:
        journal_clean = text[journal_match.end():].strip()

    if not chat_match and not journal_match:
        lines = [ln for ln in text.splitlines() if ln.strip()]
        if lines:
            chat_clean = lines[0].strip()
            journal_clean = "\n".join(lines[1:]).strip()
        else:
            chat_clean = text.strip()

    if not chat_clean and journal_clean:
        chat_clean = "(advisor produced no chat line)"
    if not journal_clean and chat_clean:
        journal_clean = "(no journal entry produced)"
    if not chat_clean and not journal_clean:
        chat_clean = "(advisor produced no chat line)"
        journal_clean = "(no journal entry produced)"

    chat_clean = chat_clean[:280]

    return chat_clean, journal_clean


def generate_advisor_line(
    image_b64: str,
    journal: Journal,
    history: list[str],
    on_demand_question: str | None = None,
) -> str:
    """Returns the CHAT line. Appends a JOURNAL section to `journal` as a side effect."""
    journal_text = journal.read()

    recent_chat_block = "\n".join(history) if history else "(empty)"

    user_parts = [
        f"SESSION_JOURNAL_SO_FAR:\n{journal_text}",
        f"RECENT_CHAT (last 20 lines, mixed chatter and advisor):\n{recent_chat_block}",
    ]
    if on_demand_question:
        user_parts.append(f"PLAYER_QUESTION: {on_demand_question}")
    user_parts.append("The current screenshot is attached. Produce CHAT and JOURNAL sections.")

    user_text = "\n\n".join(user_parts)

    reasoning = (
        config.ADVISOR_REASONING_ONDEMAND
        if on_demand_question
        else config.ADVISOR_REASONING_PERIODIC
    )

    import llm_client  # lazy: raises at import if OPENROUTER_API_KEY is unset

    output = llm_client.call(
        model=config.MODEL_ADVISOR,
        system=_ADVISOR_SYSTEM_PROMPT,
        user_text=user_text,
        image_b64=image_b64,
        reasoning=reasoning,
        temperature=config.TEMPERATURE_ADVISOR,
        max_tokens=600,
    )

    chat_line, journal_entry = parse_advisor_output(output)
    journal.append(journal_entry)
    return chat_line


if __name__ == "__main__":
    fixtures = [
        (
            "well-formed",
            "CHAT: traffic is bad\n\nJOURNAL: east arterial congested at peak.",
            ("traffic is bad", "east arterial congested at peak."),
        ),
        (
            "markdown-wrapped labels",
            "**CHAT:** test\n\n**JOURNAL:** test journal",
            ("test", "test journal"),
        ),
        (
            "no labels",
            "just a single observation about traffic.",
            ("just a single observation about traffic.", "(no journal entry produced)"),
        ),
    ]

    all_passed = True
    for name, input_text, (expected_chat, expected_journal) in fixtures:
        chat, journal_entry = parse_advisor_output(input_text)
        chat_ok = chat == expected_chat
        journal_ok = journal_entry == expected_journal
        passed = chat_ok and journal_ok
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_passed = False
        print(f"[{status}] {name}")
        if not passed:
            if not chat_ok:
                print(f"  chat    got:      {chat!r}")
                print(f"  chat    expected: {expected_chat!r}")
            if not journal_ok:
                print(f"  journal got:      {journal_entry!r}")
                print(f"  journal expected: {expected_journal!r}")
