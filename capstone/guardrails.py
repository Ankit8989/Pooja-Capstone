"""PII guardrail: remove or redact PII from text before storing in memory."""
import re
from typing import List


# Patterns for common PII (simplified; extend as needed)
EMAIL_PATTERN = re.compile(
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    re.IGNORECASE
)
PHONE_PATTERN = re.compile(
    r"\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b"
)
SSN_PATTERN = re.compile(
    r"\b[0-9]{3}-[0-9]{2}-[0-9]{4}\b"
)
CREDIT_CARD_PATTERN = re.compile(
    r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14})\b"
)

# Placeholder for redaction
REDACT = "[REDACTED]"


def redact_pii(text: str) -> str:
    """Redact PII from text and return cleaned string."""
    if not text or not isinstance(text, str):
        return text
    out = text
    out = EMAIL_PATTERN.sub(REDACT, out)
    out = PHONE_PATTERN.sub(REDACT, out)
    out = SSN_PATTERN.sub(REDACT, out)
    out = CREDIT_CARD_PATTERN.sub(REDACT, out)
    return out


def redact_pii_in_messages(messages: List[dict]) -> List[dict]:
    """
    Redact PII in a list of message dicts (e.g. for memory storage).
    Expects items with 'content' or 'parts' or 'text' keys.
    """
    result = []
    for msg in messages:
        msg = dict(msg)
        if "content" in msg and isinstance(msg["content"], str):
            msg["content"] = redact_pii(msg["content"])
        if "text" in msg and isinstance(msg["text"], str):
            msg["text"] = redact_pii(msg["text"])
        if "parts" in msg and isinstance(msg["parts"], list):
            new_parts = []
            for p in msg["parts"]:
                if isinstance(p, dict) and "content" in p and isinstance(p["content"], str):
                    new_parts.append({**p, "content": redact_pii(p["content"])})
                else:
                    new_parts.append(p)
            msg["parts"] = new_parts
        result.append(msg)
    return result
