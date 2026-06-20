"""Single OpenRouter client used by both LLM tiers.

OpenRouter exposes an OpenAI-compatible API. The `reasoning` parameter is
OpenRouter-specific and is passed via `extra_body` per
https://openrouter.ai/docs/guides/best-practices/reasoning-tokens.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from openai import OpenAI

from config import OPENROUTER_APP_TITLE

load_dotenv()

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError(
                "OPENROUTER_API_KEY not set. Copy .env.example to .env and fill it in, "
                "or set the env var directly."
            )
        _client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
            default_headers={"X-Title": OPENROUTER_APP_TITLE},
        )
    return _client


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
    """Single chat completion. Returns the assistant message text, stripped.

    Image input uses OpenAI-style `image_url` with a base64 data URL, which
    OpenRouter accepts and forwards to vision-capable models.
    """
    user_content: list[dict] = []
    if image_b64:
        user_content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{image_b64}"},
            }
        )
    user_content.append({"type": "text", "text": user_text})

    extra: dict = {}
    if reasoning is not None:
        extra["reasoning"] = reasoning

    resp = _get_client().chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_content},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
        extra_body=extra,
    )
    content = resp.choices[0].message.content or ""
    return content.strip()


if __name__ == "__main__":
    # Smoke test: one call to each model with no image.
    from config import (
        ADVISOR_REASONING_PERIODIC,
        CHATTER_REASONING,
        MODEL_ADVISOR,
        MODEL_CHATTER,
    )

    print(f"[chatter:{MODEL_CHATTER}]")
    print(
        call(
            model=MODEL_CHATTER,
            system="You are a Twitch chatter. Reply with one short, irreverent line.",
            user_text="say something about cities skylines 2 traffic",
            reasoning=CHATTER_REASONING,
            temperature=0.95,
            max_tokens=80,
        )
    )

    print(f"\n[advisor:{MODEL_ADVISOR}]")
    print(
        call(
            model=MODEL_ADVISOR,
            system="You are a city planning advisor. Reply with one concise sentence.",
            user_text="what's the most common cause of traffic jams in CS2?",
            reasoning=ADVISOR_REASONING_PERIODIC,
            temperature=0.4,
            max_tokens=160,
        )
    )
