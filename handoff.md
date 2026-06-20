# CS2 Chat Sim

Project spec and handoff brief for a Twitch-chat-style co-pilot for Cities Skylines 2 sessions. Two AI tiers running in parallel: a fast comedic **chatter** simulating live audience reactions, and a slower **advisor** that watches the city, accumulates a session journal, and surfaces real urbanism guidance in the chat panel. The advisor is the soul of the project. The chatter is the delivery format.

Inspired by [EposNix/TwitchChatLLM](https://github.com/EposNix/TwitchChatLLM) (clone the vibe, not the code) and the broader idea that an LLM with continuous game-state awareness can act as a wiki-as-a-guide, not just a noise generator.

## Why two tiers, not one

If we only had the chatter, this is just a comedic toy. If we only had the advisor, it's a sterile pop-up coach. Together they create something more interesting: the advisor's outputs become part of the chatter's history context, so the chatters react to the advisor in character. The doomer scoffs. The NIMBY rejects every suggestion. The lore_guy fact-checks. This costs nothing extra and makes the whole thing feel like an actual stream rather than two features bolted together.

## Architecture overview

```
                    ┌──────────────┐
                    │   capture    │  mss + dHash, every 2s
                    └──────┬───────┘
                           │
           ┌───────────────┴───────────────┐
           │                               │
           ▼                               ▼
   ┌──────────────┐                ┌──────────────┐
   │   chatter    │                │   advisor    │
   │  Grok 4.1    │                │  Gemini 3    │
   │  Fast        │                │  Flash       │
   │              │                │              │
   │  every       │                │  every       │
   │  8-15s       │                │  3-5 min     │
   │  scene-gated │                │  + on-demand │
   │              │                │  + journal   │
   └──────┬───────┘                └──────┬───────┘
          │                               │
          │      ┌─────────────────┐      │
          └─────▶│   shared queue  │◀─────┘
                 └─────────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │   overlay    │  windowed or transparent
                    └──────────────┘

  (advisor messages also feed back into chatter's history context,
   so chatters react to advisor messages in character)
```

## Decisions locked in

Do not relitigate during implementation.

- **Backend**: OpenRouter via the `openai` Python SDK with `base_url="https://openrouter.ai/api/v1"`. No Claude Agent SDK, no direct Anthropic API. Single auth path, single client.
- **Chatter model**: `x-ai/grok-4.1-fast`. $0.20/M input, $0.50/M output. 2M context, multimodal, reasoning OFF by default (we want fast and chaotic). Grok was picked for vibe match: irreverent personality fits Twitch chat better than the more polite Gemini/Claude voices.
- **Advisor model**: `google/gemini-3-flash-preview`. $0.50/M input, $3/M output. 1M context, multimodal, configurable thinking levels (minimal/low/medium/high). Strong reasoning at Flash speed, native vision, big enough context to hold a long session journal without compaction.
- **Cadence**:
  - Chatter: 2s tick, dHash gate, 6s min interval between generations, 20s max quiet (generate even if scene unchanged).
  - Advisor: 3-5 min periodic, plus on-demand via moderator input, plus event-triggered when major scene changes detected (milestone popup, big traffic shift, etc.) Event triggers are a v2 enhancement, not v1.
- **Thinking budgets**:
  - Chatter: reasoning disabled.
  - Advisor periodic: thinking level `low`. Good signal-to-cost ratio.
  - Advisor on-demand (moderator question): thinking level `medium`.
- **History**: 20-line rolling deque shared with both tiers. Advisor messages appear in this history tagged `[ADVISOR]`, so the chatter system prompt knows to react to them.
- **Journal**: markdown file at `./journal/session-{date}.md`. Advisor reads at start of each call, appends a summary entry at the end. Persists across the session, can grow unbounded (1M context handles it).
- **History format for chatter**: `username: text` lines, plus `[ADVISOR]: text` lines mixed in chronologically.
- **Image**: Pillow contain to 1280px on the longest edge, PNG, base64.
- **UI**: Two modes. Windowed dock and transparent overlay (OBS-friendly). Toggle via config and CLI flag. Advisor messages get a distinct visual treatment: 🏛️ prefix, accent color, slight separator above.
- **Concurrency**: Threading. Capture and both LLM tiers run in worker threads, tkinter on main thread, queue-based UI updates.
- **Rate limit awareness**: Hard daily call cap per tier, configurable. Counter visible in UI. Graceful error surface on auth/rate failures.
- **Content rails**: None added. Grok is loose by design and that is the point of choosing it over Gemini/Claude for this tier. The chatter system prompt instructs the model to match real Twitch-chat voice. Output may include slurs, jabs at real public figures, vulgarity, and other edgy content. This is intended for personal-use vibe simulation. A `SAFE_MODE` config flag is provided for the eventual case of public streaming, but defaults to off.

## Open questions to resolve during build

1. **Event-trigger heuristics for advisor**. v1 just uses periodic + on-demand. v2 should detect milestone notifications, disasters, big traffic-color shifts. May need a tiny visual classifier or just keyword detection on a fast-cheap model. Defer to v2.
2. **Journal compaction strategy**. Gemini 3 Flash's 1M context handles many hours of session journal, but for multi-day campaigns we need a "session N start, session N-1 summary" pattern. Defer.
3. **Advisor cadence may feel intrusive or absent**. 3-5 min is a guess. Tune through actual play. Consider making it configurable from the UI input ("/advisor on", "/advisor 10min", etc.)
4. **Gemini 3 Flash Preview is "preview"**. Likely to be promoted or replaced. Keep the model string in config so it's a one-line swap.

## Prereqs

- Python 3.10+
- OpenRouter API key (https://openrouter.ai/settings/keys), set as `OPENROUTER_API_KEY` env var
- Deps: `openai`, `mss`, `Pillow`, `imagehash` (or implement dHash inline), `python-dotenv`

## File structure

```
cs2-chat-sim/
├── CLAUDE.md
├── README.md
├── pyproject.toml
├── .env.example
├── config.py
├── personalities.py
├── usernames.py
├── capture.py
├── llm_client.py          # OpenRouter wrapper, shared by both tiers
├── chatter.py             # tier 1 logic
├── advisor.py             # tier 2 logic
├── journal.py             # session memory file I/O
├── chat_engine.py         # orchestrates both tiers, shared state
├── overlay.py             # tkinter UI (windowed + overlay modes)
├── main.py                # entry point, argparse
└── journal/               # generated session journals
```

## Module specs

### config.py

Every tunable in one place.

```python
TICK_SEC = 2.0
DHASH_THRESHOLD = 8

# Chatter cadence
CHATTER_MIN_INTERVAL_SEC = 6.0
CHATTER_MAX_QUIET_SEC = 20.0
CHATTER_DAILY_CAP = 800

# Advisor cadence
ADVISOR_PERIODIC_SEC = 240          # 4 min default
ADVISOR_DAILY_CAP = 80

# History
HISTORY_LEN = 20
TEMPERATURE_CHATTER = 0.95
TEMPERATURE_ADVISOR = 0.4

# Models
MODEL_CHATTER = "x-ai/grok-4.1-fast"
MODEL_ADVISOR = "google/gemini-3-flash-preview"

# Reasoning settings (passed via OpenRouter `reasoning` param)
CHATTER_REASONING = {"enabled": False}
ADVISOR_REASONING_PERIODIC = {"effort": "low"}
ADVISOR_REASONING_ONDEMAND = {"effort": "medium"}

# Image
IMG_MAX_DIM = 1280

# UI
UI_MODE = "windowed"                # "windowed" | "overlay"
WINDOW_WIDTH = 460
WINDOW_HEIGHT = 720
ADVISOR_COLOR = "#FFD166"           # warm yellow, distinct from chatter colors
ADVISOR_PREFIX = "🏛️ ADVISOR"

# Content
SAFE_MODE = False                   # True appends Twitch-ToS guardrails to chatter prompt
```

### personalities.py

CS2-flavored chatter archetypes. Sample one per chatter generation, weight against repeating recent ones. Each is a short behavioral instruction injected into the chatter system prompt.

```python
PERSONALITIES = {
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
```

`advisor_skeptic` and `advisor_stan` are reaction-flavored personalities specifically for when the advisor has just spoken. The chatter system prompt makes them more likely to be sampled when the most recent history line is `[ADVISOR]:`.

### usernames.py

Pool of ~30 CS2-flavored chatter names: `RoundaboutGremlin`, `ZoningSicko`, `ChirpDestroyer`, `cim_simp`, `ProfDeathRay`, `SimCity4Andy`, `ParkingMinimum`, etc. Append random 1-3 digit suffix. Color pool 12 hex colors, distinct from `ADVISOR_COLOR`.

The advisor itself does not use this pool. It always renders as `🏛️ ADVISOR` with `ADVISOR_COLOR`.

### capture.py

```python
def capture_primary() -> tuple[str, int]:
    """Returns (base64_png_str, dhash_int)."""
    # mss grab primary monitor
    # contain to IMG_MAX_DIM longest edge
    # compute 8x8 dHash on grayscale version
    # encode PNG to base64
    # return (b64, hash_int)

def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")
```

### journal.py

```python
class Journal:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text(f"# Session journal {datetime.now():%Y-%m-%d}\n\n")

    def read(self) -> str:
        return self.path.read_text()

    def append(self, entry: str) -> None:
        ts = datetime.now().strftime("%H:%M")
        with self.path.open("a") as f:
            f.write(f"\n## {ts}\n{entry.strip()}\n")
```

Format: timestamped sections in chronological order. Each entry is the advisor's structured summary of what it observed (~3-5 sentences). The advisor reads the full file on each call, so it has cumulative context on the city's history.

### llm_client.py

Single shared client. Both tiers go through this.

```python
import os
from openai import OpenAI

_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)

def call(
    *,
    model: str,
    system: str,
    user_text: str,
    image_b64: str | None = None,
    reasoning: dict | None = None,
    temperature: float = 0.7,
    max_tokens: int = 400,
) -> str:
    user_content = []
    if image_b64:
        # OpenRouter accepts OpenAI-style image_url with data URLs
        user_content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{image_b64}"},
        })
    user_content.append({"type": "text", "text": user_text})

    extra = {}
    if reasoning is not None:
        extra["reasoning"] = reasoning

    resp = _client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_content},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
        extra_body=extra,
    )
    return resp.choices[0].message.content.strip()
```

The `extra_body` plumbing is how OpenRouter's `reasoning` parameter gets passed through the OpenAI SDK. Verify this against current OpenRouter docs at https://openrouter.ai/docs/use-cases/reasoning-tokens.

### chatter.py

```python
def generate_chatter_line(image_b64: str, history: list[str]) -> tuple[str, str]:
    """Returns (personality_key, line_text)."""
    last_was_advisor = bool(history) and history[-1].startswith("[ADVISOR]:")
    personality = sample_personality(
        recent_keys=_recent_personalities,
        bias_advisor_reaction=last_was_advisor,
    )
    system = build_chatter_system_prompt(personality)
    user_text = format_chatter_user_text(history)
    line = llm_client.call(
        model=MODEL_CHATTER,
        system=system,
        user_text=user_text,
        image_b64=image_b64,
        reasoning=CHATTER_REASONING,
        temperature=TEMPERATURE_CHATTER,
        max_tokens=80,
    )
    return personality, sanitize(line)
```

Chatter system prompt template (default, `SAFE_MODE` off):

```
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
fit the personality and moment. Stay on-topic about CS2 and what is on screen.
```

If `SAFE_MODE` is enabled (for streaming), append:

```
HARD RULES: No slurs. No attacks on identifiable people. Keep it Twitch-ToS-compliant.
```

### advisor.py

```python
def generate_advisor_line(
    image_b64: str,
    journal: Journal,
    history: list[str],
    on_demand_question: str | None = None,
) -> str:
    journal_text = journal.read()
    system = build_advisor_system_prompt()
    user_text = format_advisor_user_text(
        journal_text=journal_text,
        recent_chat=history,
        question=on_demand_question,
    )
    reasoning = (
        ADVISOR_REASONING_ONDEMAND if on_demand_question else ADVISOR_REASONING_PERIODIC
    )
    output = llm_client.call(
        model=MODEL_ADVISOR,
        system=system,
        user_text=user_text,
        image_b64=image_b64,
        reasoning=reasoning,
        temperature=TEMPERATURE_ADVISOR,
        max_tokens=600,
    )

    # Parse output. Advisor returns two sections:
    # CHAT: <single short line for the chat panel>
    # JOURNAL: <multi-sentence summary for the journal file>
    chat_line, journal_entry = parse_advisor_output(output)
    journal.append(journal_entry)
    return chat_line
```

Advisor system prompt template:

```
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
both sections briefly.
```

Advisor user message structure:

```
SESSION_JOURNAL_SO_FAR:
{full journal markdown}

RECENT_CHAT (last 20 lines, mixed chatter and advisor):
{joined history}

{if on_demand_question: PLAYER_QUESTION: <question>}

The current screenshot is attached. Produce CHAT and JOURNAL sections.
```

### chat_engine.py

Orchestrator. Owns shared state, runs both tiers as separate threads.

```python
class ChatEngine:
    def __init__(self, ui_queue, config):
        self.ui_queue = ui_queue
        self.history = deque(maxlen=HISTORY_LEN)
        self.journal = Journal(config.journal_path)
        self.last_capture_b64 = None
        self.last_hash = 0
        self.last_chatter_time = 0
        self.last_advisor_time = 0
        self.chatter_calls = 0
        self.advisor_calls = 0
        self.running = False
        self.pending_question = None       # set by UI on moderator input
        self._cap_lock = threading.Lock()

    def start(self):
        self.running = True
        threading.Thread(target=self._capture_loop, daemon=True).start()
        threading.Thread(target=self._chatter_loop, daemon=True).start()
        threading.Thread(target=self._advisor_loop, daemon=True).start()

    def _capture_loop(self):
        # tick every TICK_SEC, capture, update last_capture_b64 + last_hash
        ...

    def _chatter_loop(self):
        # check scene-change + interval + cap, call chatter, push to queue + history
        ...

    def _advisor_loop(self):
        # check periodic interval OR pending_question, call advisor, push to queue + history
        ...

    def submit_moderator_question(self, q: str):
        self.pending_question = q
```

Three threads keeps the logic clean. Chatter and advisor poll a shared `last_capture_b64` instead of capturing themselves. Saves redundant captures and keeps the dHash-gating logic in one place.

Push order to UI queue is `(source, prefix, color, text)` where source is `"chatter"` or `"advisor"` so the overlay can style differently.

### overlay.py

Shared message queue interface, two render modes.

**Windowed mode**: dark theme, scrollable Text widget, Entry box at bottom, always-on-top.

Advisor messages get distinct rendering:
- Prefix `🏛️ ADVISOR` in `ADVISOR_COLOR`
- Light separator line above (`─────`)
- Slightly larger or bold font

**Overlay mode**: transparent root window via `wm_attributes("-transparentcolor", ...)`, click-through via Win32 `WS_EX_TRANSPARENT` flag, no decorations. Chat lines fade after 30s. Advisor messages persist 60s (longer dwell because they have more useful info).

Both modes share the queue interface from the engine.

The Entry box submits to `engine.submit_moderator_question()`. The engine routes:
- Plain text → moderator question to advisor
- Slash commands → control:
  - `/advisor` → force advisor call now
  - `/advisor pause` → pause advisor loop
  - `/advisor 10` → set advisor periodic to 10 min
  - `/safe on` → enable `SAFE_MODE` for the chatter (use before screensharing)
  - `/safe off` → disable `SAFE_MODE`
  - `/clear` → clear visible chat (does not clear history or journal)

### main.py

```python
parser = argparse.ArgumentParser()
parser.add_argument("--mode", choices=["windowed", "overlay"], default="windowed")
parser.add_argument("--no-mod-input", action="store_true")
parser.add_argument("--debug-screenshot", action="store_true")
parser.add_argument("--journal-name", default=None,
                    help="resume an existing journal file by name")
# build root, engine, start, mainloop
```

## Build order

1. `config.py`, `personalities.py`, `usernames.py` (pure data)
2. `capture.py` standalone, smoke test grab + hash
3. `journal.py` standalone, smoke test read/append cycle
4. **`llm_client.py` standalone, smoke test with both models**. Real CS2 screenshot, verify image_url data URL pattern works through OpenRouter for both Grok and Gemini. Most likely place to hit a snag.
5. `chatter.py` end-to-end console output
6. `advisor.py` end-to-end console output, verify CHAT/JOURNAL parsing
7. `chat_engine.py` orchestrating both tiers, console output
8. `overlay.py` windowed mode
9. `overlay.py` transparent overlay mode
10. Polish: rate-limit counters in UI, slash-command parsing, advisor message styling

## Testing notes

- Smoke-test `llm_client.call()` against any random screenshot for both models before integrating. End-to-end latency target: under 3s for chatter, under 6s for advisor at low thinking.
- Verify the chatter actually reacts to advisor messages. Inject a fake `[ADVISOR]:` line into history and run a chatter generation. Should react in character. If it ignores the advisor and just describes the screenshot, the system prompt needs strengthening.
- Test the `parse_advisor_output()` function against several real advisor calls. It must reliably split CHAT/JOURNAL even when the model adds extra prose.
- Tune `DHASH_THRESHOLD` against a CS2 video clip. Want pause states to skip generation, speed-3 play to trigger naturally.

## Cost estimate

Assuming a 2-hour session at heavy use:

- Chatter: ~600 calls × ($0.000175 each) = $0.10
- Advisor: ~30 calls (24 periodic + 6 on-demand) × ($0.005 each at low thinking) = $0.15
- **Per session: ~$0.25**
- **$40 OpenRouter credits last ~150 sessions**

Worst case with `medium` thinking on every advisor call: maybe $0.50/session.

## Known risks

- **Image input via OpenRouter for Grok**. OpenAI-style `image_url` data URLs are standard and should work for Grok, but verify on day one. If Grok rejects them through OpenRouter, fall back to a different vision model for chatter (Qwen3.5 VL Flash at $0.065/$0.26 is the cheap alternative, slightly less personality).
- **Gemini 3 Flash Preview is preview-tagged**. Likely promoted or replaced within a few months. Keep `MODEL_ADVISOR` swappable. `gemini-3.1-flash-lite-preview` at $0.25/$1.50 is a fallback if the cost matters more than the reasoning depth.
- **Click-through transparent overlay on Windows is fiddly**. Allocate time for win32 edge cases. Windowed mode must work first regardless.
- **Output is unfiltered by design** when `SAFE_MODE = False`. Chatter prompt does not constrain content. Output will include slurs, jabs at real people, vulgarity, edgy humor. This is intentional and the reason Grok was chosen for this tier. Practical implications: do not screenshare or stream this publicly without flipping `SAFE_MODE = True`; do not repost output to public forums without review; Twitch ToS prohibits this content if you ever stream it. Treat the output as ephemeral personal-use vibe simulation, same as muttering at the screen during gameplay.
- **Journal grows unbounded**. v1 ignores this. Single multi-hour session fits comfortably in 1M context. Multi-day campaigns will need a compaction strategy.

## v2 stretch goals

Defer until v1 is stable and played with:

- **Deep analysis tier**. `deepseek/deepseek-v4-pro` at xhigh reasoning, on-demand only, takes the full journal and produces a strategic postmortem. Fires on `/postmortem` slash command or at session end. V4 Pro is text-only so this tier wouldn't see the screen, just the accumulated journal. ~$0.05/call at xhigh.
- **Event-driven advisor triggers**. Detect milestone popups, disasters, big traffic-color shifts. Fire advisor automatically on these events.
- **Persistent regular chatters**. Sticky username + personality assignments that reappear across sessions. Major "feel alive" upgrade.
- **CS2 wiki RAG**. Grounding for the advisor against actual CS2 wiki content. Bigger lift.
- **Twitch-style polls and donations**. Faux engagement features.
- **Voice output**. Pipe advisor messages through Gemini 3.1 Flash TTS for actual stream-style narration. $1/$20 pricing means this is "occasional" not "every line."
