from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent
JOURNAL_DIR = BASE_DIR / "journal"
PLANNING_GUIDE_PATH = BASE_DIR / "cs2-master-planning-guide.md"

# Capture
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

# Reasoning settings (passed via OpenRouter `reasoning` param in extra_body)
CHATTER_REASONING = {"enabled": False}
ADVISOR_REASONING_PERIODIC = {"effort": "low"}
ADVISOR_REASONING_ONDEMAND = {"effort": "medium"}

# OpenRouter app attribution (sent as headers)
OPENROUTER_APP_TITLE = "CS2 Chat Sim"

# Image
IMG_MAX_DIM = 1280

# UI
UI_MODE = "windowed"                # "windowed" | "overlay"
WINDOW_WIDTH = 460
WINDOW_HEIGHT = 720
ADVISOR_COLOR = "#FFD166"           # warm yellow, distinct from chatter colors
ADVISOR_PREFIX = "\U0001F3DB ADVISOR"   # 🏛️ ADVISOR
CHATTER_FADE_SEC = 30               # overlay-mode dwell
ADVISOR_FADE_SEC = 60               # overlay-mode dwell, longer for higher-info messages

# Content
SAFE_MODE = False                   # True appends Twitch-ToS guardrails to chatter prompt
