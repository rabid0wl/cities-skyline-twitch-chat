# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project state

Greenfield. The repo currently contains only [handoff.md](handoff.md), which is the authoritative spec. Read it before any non-trivial work — it locks in model choices, cadences, prompts, and the threading model. Decisions in the "Decisions locked in" section are not to be relitigated.

Build order is enumerated at the bottom of handoff.md and should be followed; the `llm_client.py` smoke test against both models is the highest-risk step and should happen before anything depends on it.

## Architecture in one paragraph

Two LLM tiers run in parallel against the same screen capture and shared 20-line rolling history. **Chatter** (`x-ai/grok-4.1-fast`, reasoning off) fires every 6–20s gated by a dHash scene-change check, producing single Twitch-style chat lines in randomly sampled CS2-flavored personas. **Advisor** (`google/gemini-3-flash-preview`, low/medium thinking) fires every 3–5 minutes plus on-demand, reads a persistent markdown journal at the start of every call, and writes back a structured CHAT/JOURNAL pair — the CHAT line goes into the shared history tagged `[ADVISOR]:` so the chatter reacts to it in character on the next tick. Capture, chatter, and advisor each run as their own worker thread; tkinter owns the main thread; communication is queue-based. The journal is the advisor's continuity mechanism and grows unbounded within a session (Gemini's 1M context absorbs it).

The two tiers feeding each other's context is the load-bearing design choice — it's why this is more than a noise generator or a sterile coach.

## Backend (locked)

- **Single auth path**: OpenRouter via the `openai` Python SDK with `base_url="https://openrouter.ai/api/v1"`. Do not introduce the Anthropic SDK or direct provider calls.
- **Reasoning parameter** flows through the OpenAI SDK via `extra_body={"reasoning": {...}}`. Verify shape against https://openrouter.ai/docs/use-cases/reasoning-tokens before/while wiring `llm_client.py`.
- **Image input** uses OpenAI-style `image_url` with `data:image/png;base64,...` data URLs. Day-one risk: confirm Grok accepts this through OpenRouter; Qwen3.5 VL Flash is the documented fallback.
- **Models live in `config.py`** so swapping (especially the preview-tagged advisor model) is one line.

## Commands

Nothing is built yet. Once the modules exist:

```bash
# install (after pyproject.toml is authored)
pip install -e .

# env
cp .env.example .env   # then fill in OPENROUTER_API_KEY

# run
python main.py                          # windowed mode
python main.py --mode overlay           # transparent OBS-friendly overlay
python main.py --journal-name session-2026-05-03.md   # resume a journal
python main.py --debug-screenshot       # capture diagnostics
```

No test framework or linter is specified in the spec. Smoke tests are described inline in handoff.md "Testing notes" — the most important is verifying the chatter actually reacts to an injected `[ADVISOR]:` history line rather than ignoring it to describe the screenshot.

## Content policy — read before touching prompts

The chatter is intentionally unfiltered when `SAFE_MODE = False` (the default). Output may include slurs, jabs at real people, and vulgarity; this is why Grok was chosen over Gemini/Claude for that tier. Do not add guardrails to the chatter system prompt unless `SAFE_MODE` is on or the user explicitly asks. The `/safe on` slash command is the runtime switch for screensharing.

The advisor is a separate tier and should remain grounded, knowledgeable, and on-topic regardless of `SAFE_MODE`.

## Things that are easy to get wrong

- **History format**: chatter lines are `username: text`; advisor lines are `[ADVISOR]: text`; both share the same deque chronologically. The chatter's system prompt depends on this exact tagging to know when to react to the advisor.
- **Personality sampling** weights against recent repeats, and biases toward `advisor_skeptic` / `advisor_stan` when the most recent history line starts with `[ADVISOR]:`.
- **Advisor output parsing**: the model returns two labeled sections (`CHAT:` and `JOURNAL:`). Only the CHAT line goes to history/UI; only the JOURNAL paragraph appends to the markdown file. Parser must be tolerant to extra prose.
- **Capture is centralized** in `chat_engine.py`'s capture loop. Both LLM threads read `last_capture_b64` rather than capturing themselves, so dHash gating stays in one place.
- **Daily caps** (`CHATTER_DAILY_CAP`, `ADVISOR_DAILY_CAP`) are hard limits with a UI counter — surface auth/rate failures gracefully rather than crashing the loop.

## Reference grounding (cs2-master-planning-guide.md)

A CS2 master planning guide lives at the project root and is wired into both tiers:

- **Advisor** loads the full guide into its system prompt at module import (`advisor._load_planning_guide`). If the file is missing the advisor falls back to a bare prompt and prints to stderr — does not crash. The model is instructed to internalize, not quote.
- **Chatter** has a hand-distilled brief (`chatter._GUIDE_BRIEF`) that is conditionally appended only when the sampled personality is in `personalities.INFORMED_PERSONALITIES` (currently 13 of 23 archetypes — the knowledge-driven ones like `traffic_engineer`, `lore_guy`, `advisor_skeptic`; not flavor archetypes like `cheerleader` or `aesthetic_critic`). If the guide markdown changes substantially, the brief is hand-maintained and must be refreshed there.

Path to the guide is `config.PLANNING_GUIDE_PATH`.
