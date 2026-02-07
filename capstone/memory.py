"""Persistent memory: conversation history and user preferences. PII redacted before storage."""
from __future__ import annotations

import json
from typing import Any, List, Optional

from config import MEMORY_PATH, PREFERENCES_PATH
from guardrails import redact_pii, redact_pii_in_messages


def _ensure_parent(p: "Any") -> None:
    p.parent.mkdir(parents=True, exist_ok=True)


def load_conversation() -> List[dict]:
    """Load conversation history from disk. Returns list of message-like dicts."""
    if not MEMORY_PATH.exists():
        return []
    try:
        raw = json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, list) else []
    except Exception:
        return []


def save_conversation(messages: List[dict], redact: bool = True) -> None:
    """Save conversation to disk. If redact=True, PII is redacted before saving."""
    _ensure_parent(MEMORY_PATH)
    to_save = redact_pii_in_messages(messages) if redact else messages
    MEMORY_PATH.write_text(
        json.dumps(to_save, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def append_to_conversation(new_messages: List[dict], redact: bool = True) -> None:
    """Append new messages to stored conversation and persist (with PII redaction)."""
    existing = load_conversation()
    to_append = redact_pii_in_messages(new_messages) if redact else new_messages
    save_conversation(existing + to_append, redact=False)


def load_preferences() -> dict:
    """Load user preferences from disk."""
    if not PREFERENCES_PATH.exists():
        return {}
    try:
        raw = json.loads(PREFERENCES_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def save_preferences(prefs: dict) -> None:
    """Save user preferences. Keys/values are not redacted; keep preferences generic."""
    _ensure_parent(PREFERENCES_PATH)
    PREFERENCES_PATH.write_text(
        json.dumps(prefs, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def update_preference(key: str, value: Any) -> None:
    """Merge a single preference into stored preferences and save."""
    prefs = load_preferences()
    prefs[key] = value
    save_preferences(prefs)


def get_preferences_context() -> str:
    """Return a short string summarizing stored preferences for inclusion in prompts."""
    prefs = load_preferences()
    if not prefs:
        return ""
    parts = [f"- {k}: {v}" for k, v in prefs.items()]
    return "User preferences:\n" + "\n".join(parts)
