"""Thin wrapper around the Anthropic SDK for Supplier Rescue AI.

The API key is read from the .env file (ANTHROPIC_API_KEY). All AI calls in the
app should go through this module so the model and settings live in one place.

Also here: retry/timeout settings, and a running count of tokens and estimated
cost, so the demo can report a real cost per email (see `usage_summary`).
"""

import os
from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional

import anthropic
from dotenv import load_dotenv

import activity_log

load_dotenv()

# Haiku is the cheapest Claude model and is enough for reading one email.
# Override it by setting CLAUDE_MODEL in .env.
DEFAULT_MODEL = "claude-haiku-5-5"
MODEL = os.getenv("CLAUDE_MODEL", DEFAULT_MODEL)

# The SDK retries busy/overloaded/network failures with a growing wait between
# tries. The default timeout is 10 minutes, far too long for a live demo.
MAX_RETRIES = 3
TIMEOUT_SECONDS = 60.0

# US dollars per million tokens: (input, output). Published prices for prompts
# up to 100K tokens (ours are tiny). Check the Anthropic pricing page before
# quoting a figure on a slide. A model missing here gets no cost estimate.
PRICES_PER_MILLION = {
    "claude-haiku-5-5": (Decimal("0.10"), Decimal("0.50")),
    "claude-sonnet-5-5": (Decimal("2.00"), Decimal("10.00")),
    "claude-opus-5-5": (Decimal("4.00"), Decimal("20.00")),
}


class MissingApiKeyError(RuntimeError):
    """Raised when Claude is needed but no ANTHROPIC_API_KEY is set in .env."""


@dataclass(frozen=True)
class UsageSummary:
    calls: int
    input_tokens: int
    output_tokens: int
    # None when any call used a model whose price is not listed above.
    estimated_cost_usd: Optional[Decimal]


# One entry per successful call: (model, input tokens, output tokens).
# Shared by everyone using this process, which is fine for a one-laptop demo.
_usage_log: List[tuple] = []


def reset_usage() -> None:
    """Start the usage count again (for example before each demo run)."""
    _usage_log.clear()


def usage_summary() -> UsageSummary:
    """Calls, tokens and estimated cost since the last `reset_usage`."""
    cost: Optional[Decimal] = Decimal("0")
    for model, tokens_in, tokens_out in _usage_log:
        price = PRICES_PER_MILLION.get(model)
        if price is None:
            cost = None
            break
        cost += (tokens_in * price[0] + tokens_out * price[1]) / Decimal(1_000_000)
    return UsageSummary(
        calls=len(_usage_log),
        input_tokens=sum(entry[1] for entry in _usage_log),
        output_tokens=sum(entry[2] for entry in _usage_log),
        estimated_cost_usd=cost,
    )


def has_api_key() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY", "").strip())


def get_client() -> anthropic.Anthropic:
    # Reads ANTHROPIC_API_KEY from the environment (loaded from .env above).
    return anthropic.Anthropic(max_retries=MAX_RETRIES, timeout=TIMEOUT_SECONDS)


def ask_claude(prompt: str, system: str = "", max_tokens: int = 4000) -> str:
    """Send a single prompt to Claude and return the text reply."""
    if not has_api_key():
        raise MissingApiKeyError(
            "No API key found. Add ANTHROPIC_API_KEY to the .env file."
        )
    client = get_client()
    kwargs = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system

    try:
        response = client.messages.create(**kwargs)
    except Exception as error:
        activity_log.log_event(
            "claude_error", model=MODEL, error_type=type(error).__name__, error=str(error)
        )
        raise

    usage = getattr(response, "usage", None)
    if usage is not None:
        _usage_log.append((MODEL, usage.input_tokens, usage.output_tokens))

    if response.stop_reason == "refusal":
        reply = "Claude declined this request."
    else:
        reply = "".join(block.text for block in response.content if block.type == "text")

    activity_log.log_event(
        "claude_call",
        model=MODEL,
        system=system,
        prompt=prompt,
        reply=reply,
        stop_reason=response.stop_reason,
        input_tokens=getattr(usage, "input_tokens", None),
        output_tokens=getattr(usage, "output_tokens", None),
    )
    return reply


def test_connection() -> str:
    """Quick check that the API key works. Raises on failure."""
    return ask_claude("Reply with exactly: Connection OK", max_tokens=1000)
