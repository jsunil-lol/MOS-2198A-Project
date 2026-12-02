"""A simple audit trail of what the AI did, one JSON line per event.

Each line records a time, a kind ("claude_call", "pipeline_result", ...) and
details such as what was sent to Claude and what came back. A person can open
the file to check any run. The file is git-ignored (see .gitignore) because it
holds email text.

Rules: the API key is never written, and a logging problem (full disk, locked
folder) never stops the app.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import List

LOG_PATH = Path(__file__).resolve().parent / "logs" / "activity.jsonl"


def log_event(kind: str, **details) -> None:
    """Append one event to the log. Never raises."""
    try:
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "kind": kind,
            "details": details,
        }
        line = _redact(json.dumps(event, default=str, ensure_ascii=False))
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as file:
            file.write(line + "\n")
    except Exception:  # the audit trail must never break the demo
        pass


def read_events() -> List[dict]:
    """All logged events, oldest first. Empty if nothing was logged yet."""
    try:
        text = LOG_PATH.read_text(encoding="utf-8")
    except OSError:
        return []
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def _redact(text: str) -> str:
    """Replace the API key, if it appears anywhere, before writing."""
    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if key:
        # The key may appear inside JSON-escaped text, so redact the raw form
        # and the escaped form.
        for form in {key, json.dumps(key)[1:-1]}:
            text = text.replace(form, "[redacted]")
    return text
