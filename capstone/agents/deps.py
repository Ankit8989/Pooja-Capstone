"""Shared dependencies for agents: RAG and preferences."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class Deps:
    """Dependencies passed to the orchestrator agent."""
    # Returns RAG context string for a query
    rag_search: Callable[[str], str]
    # User preferences summary string for prompts
    preferences_context: str
