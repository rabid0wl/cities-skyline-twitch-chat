# CS2 Chat Sim

A Twitch-chat-style co-pilot for **Cities: Skylines II** sessions. It watches your screen and generates a live, scrolling chat feed reacting to your city in real time — plus a separate, grounded "advisor" that periodically drops actual planning advice. Built to run on a second monitor or as a transparent OBS overlay while you build.

It's not a noise generator and it's not a sterile coach. Two LLM tiers feed each other's context: the chatter reacts in character to what the advisor says, and the advisor's running journal gives it memory across the whole session.

## How it works

Two LLM tiers run in parallel against the same screen capture and a shared 20-line rolling chat history:

- **Chatter** (`x-ai/grok-4.1-fast`, reasoning off) — fires every 6–20s, gated by a [dHash](https://en.wikipedia.org/wiki/Perceptual_hashing) scene-change check so it only pipes up when the screen actually changes. Each line is written in a randomly sampled CS2-flavored persona (NIMBY, traffic engineer, roundabout truther, doomer, "the cims aren't real," etc. — 23 archetypes in [`personalities.py`](personalities.py)).
- **Advisor** (`google/gemini-3-flash-preview`, low/medium thinking) — fires every ~4 minutes plus on demand. It reads a persistent markdown **journal** at the start of every call, then writes back a structured `CHAT`/`JOURNAL` pair. The chat line is tagged `[ADVISOR]:` and dropped into the shared history, so the chatter reacts to it in character on the next tick. The journal is the advisor's continuity mechanism and grows over the session.

Capture, chatter, and advisor each run on their own worker thread; tkinter owns the main thread; everything communicates over queues. Capture is centralized — both LLM tiers read the latest frame rather than grabbing their own, so scene-change gating stays in one place.

Both tiers are grounded in a CS2 master planning guide ([`cs2-master-planning-guide.md`](cs2-master-planning-guide.md)): the advisor loads the full guide into its system prompt, and knowledge-driven chatter personas get a hand-distilled brief.

## Requirements

- **Python 3.10+**
- An **[OpenRouter](https://openrouter.ai/) API key** (single auth path for both models)
- A display to capture (primary monitor)

Dependencies: `openai`, `mss`, `Pillow`, `python-dotenv` (see [`pyproject.toml`](pyproject.toml)).

## Setup

```bash
# 1. Install
pip install -e .

# 2. Configure your key
cp .env.example .env        # then edit .env and paste your OpenRouter key
```

`.env`:

```
OPENROUTER_API_KEY=sk-or-v1-...
```

## Usage

```bash
python main.py                                # windowed mode (default)
python main.py --mode overlay                 # transparent, OBS-friendly overlay
python main.py --journal-name my-session.md   # resume a named advisor journal
python main.py --no-mod-input                 # hide the moderator entry box
python main.py --debug-screenshot             # one-shot capture diagnostic, then exit
```

| Flag | Effect |
| --- | --- |
| `--mode {windowed,overlay}` | Windowed app vs. transparent always-on-top overlay for streaming. |
| `--journal-name NAME` | Resume an existing journal (default: `session-{today}.md` under `journal/`). |
| `--no-mod-input` | Hide the moderator entry box (windowed mode only). |
| `--debug-screenshot` | Save one frame to `debug_screenshot.png`, print its dHash, and exit. |

## Configuration

All tunables live in [`config.py`](config.py) so model swaps and cadence changes are one-liners. Highlights:

| Setting | Default | What it does |
| --- | --- | --- |
| `MODEL_CHATTER` | `x-ai/grok-4.1-fast` | Chatter model. |
| `MODEL_ADVISOR` | `google/gemini-3-flash-preview` | Advisor model. |
| `CHATTER_MIN_INTERVAL_SEC` / `CHATTER_MAX_QUIET_SEC` | `6` / `20` | Chatter cadence window. |
| `ADVISOR_PERIODIC_SEC` | `240` | Advisor periodic interval (~4 min). |
| `CHATTER_DAILY_CAP` / `ADVISOR_DAILY_CAP` | `800` / `80` | Hard daily call limits with a UI counter. |
| `DHASH_THRESHOLD` | `8` | Scene-change sensitivity for the chatter gate. |
| `SAFE_MODE` | `False` | See content note below. |

## Content note

The chatter is intentionally **unfiltered** when `SAFE_MODE = False` (the default) — that's why Grok powers that tier. Output can be crude. Flip `SAFE_MODE = True` in [`config.py`](config.py), or use the `/safe on` runtime command, to append Twitch-ToS guardrails before you screenshare. The **advisor** stays grounded and on-topic regardless.

## Project layout

| File | Role |
| --- | --- |
| [`main.py`](main.py) | Entry point, CLI args, journal path resolution. |
| [`chat_engine.py`](chat_engine.py) | Centralized capture loop + worker-thread orchestration. |
| [`chatter.py`](chatter.py) | Chatter tier: persona sampling, prompt assembly, single-line output. |
| [`advisor.py`](advisor.py) | Advisor tier: journal read/write, `CHAT`/`JOURNAL` parsing. |
| [`personalities.py`](personalities.py) | 23 chatter archetypes + weighted sampler. |
| [`usernames.py`](usernames.py) | Twitch-style username generation. |
| [`capture.py`](capture.py) | Screen capture + perceptual dHash. |
| [`journal.py`](journal.py) | Markdown journal persistence. |
| [`llm_client.py`](llm_client.py) | OpenRouter client (OpenAI SDK), reasoning + image plumbing. |
| [`overlay.py`](overlay.py) | tkinter UI — windowed and transparent-overlay modes. |
| [`config.py`](config.py) | All tunables, model IDs, cadences, caps. |
| [`cs2-master-planning-guide.md`](cs2-master-planning-guide.md) | Reference grounding for both tiers. |

## License

No license specified yet — all rights reserved by default until one is added.
