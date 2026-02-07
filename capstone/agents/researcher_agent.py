"""Researcher agent: retrieves relevant content from the second brain (RAG)."""
from __future__ import annotations

from pydantic_ai import Agent, RunContext

from config import GEMINI_MODEL
from .deps import Deps


researcher_agent = Agent(
    GEMINI_MODEL,
    deps_type=Deps,
    output_type=str,
    system_prompt=(
        "You are a research assistant for the user's second brain. "
        "When the user asks a question, use the retrieve tool to search their notes, "
        "transcripts, and recipes. Return the retrieved context only; do not invent content."
    ),
)


@researcher_agent.tool
async def retrieve(ctx: RunContext[Deps], search_query: str) -> str:
    """Retrieve relevant content from the user's second brain (notes, transcripts, recipes)."""
    return ctx.deps.rag_search(search_query)
