"""Synthesizer agent: combines retrieved context and user query into a clear answer."""
from __future__ import annotations

from pydantic_ai import Agent

from config import GEMINI_MODEL


synthesizer_agent = Agent(
    GEMINI_MODEL,
    output_type=str,
    system_prompt=(
        "You are a synthesizer. You receive: (1) retrieved context from the user's second brain, "
        "(2) the user's question. Your job is to answer the question using only the provided context. "
        "Be concise and accurate. If the context does not contain enough information, say so clearly. "
        "Do not invent details that are not in the context."
    ),
)
