"""Learning agent: extracts user preferences from conversation for persistent memory."""
from __future__ import annotations

from pydantic import BaseModel
from pydantic_ai import Agent

from config import GEMINI_MODEL


class ExtractedPreference(BaseModel):
    """A single preference extracted from the conversation."""
    key: str
    value: str


class LearningOutput(BaseModel):
    """Output of the learning agent: list of preferences to store."""
    preferences: list[ExtractedPreference]


learning_agent = Agent(
    GEMINI_MODEL,
    output_type=LearningOutput,
    system_prompt=(
        "You analyze the last exchange between the user and the assistant. "
        "Extract any clear user preferences, tastes, or stated facts about the user "
        "(e.g. 'prefers dark mode', 'allergic to nuts', 'favorite color is blue'). "
        "Return only concrete, non-PII preferences. If nothing relevant, return an empty list. "
        "Keys should be short (e.g. 'theme', 'allergies', 'favorite_color')."
    ),
)
