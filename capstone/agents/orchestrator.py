"""Orchestrator: runs researcher -> synthesizer -> learning and returns response."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any, List, Optional

from pydantic_ai import Agent, RunContext

from config import BASE_DIR, GEMINI_MODEL
import memory as mem
import rag
from .deps import Deps
from .researcher_agent import researcher_agent
from .synthesizer_agent import synthesizer_agent
from .learning_agent import learning_agent


def _rag_search(query: str) -> str:
    return rag.search_as_context(query, n_results=8)


def _get_deps() -> Deps:
    return Deps(
        rag_search=_rag_search,
        preferences_context=mem.get_preferences_context(),
    )


# Optional MCP server: exposes list_input_files and read_input_file for the input folder
_mcp_toolsets = []
try:
    from pydantic_ai.mcp import MCPServerStdio
    _mcp_script = Path(BASE_DIR) / "mcp_server.py"
    if _mcp_script.exists():
        _mcp_toolsets.append(
            MCPServerStdio(
                sys.executable,
                args=[str(_mcp_script)],
                timeout=30,
                tool_prefix="input_",  # input_list_input_files, input_read_input_file
            )
        )
except Exception:
    pass


# Main agent: has retrieve tool, optional MCP tools, and uses preferences in system prompt
orchestrator_agent = Agent(
    GEMINI_MODEL,
    deps_type=Deps,
    output_type=str,
    toolsets=_mcp_toolsets if _mcp_toolsets else [],
    system_prompt=(
        "You are the user's second brain assistant. You have access to their notes, "
        "meeting transcripts, recipes, and other stored content via the retrieve tool. "
        "If available, you also have MCP tools (input_list_input_files, input_read_input_file) "
        "to list and read files from the input folder. Consider the user's stored preferences when answering. "
        "Use retrieve to search their knowledge base, then answer clearly and helpfully. "
        "If the user asks to remember something, acknowledge it and use the retrieve tool if needed."
    ),
)


@orchestrator_agent.tool
async def retrieve(ctx: RunContext[Deps], search_query: str) -> str:
    """Search the user's second brain (notes, transcripts, recipes) for relevant content."""
    return ctx.deps.rag_search(search_query)


async def _run_learning_on_exchange(user_msg: str, assistant_msg: str) -> None:
    """Extract preferences from last exchange and save."""
    try:
        prompt = f"User said: {user_msg}\n\nAssistant said: {assistant_msg}"
        result = await learning_agent.run(prompt)
        if result.output and result.output.preferences:
            prefs = mem.load_preferences()
            for p in result.output.preferences:
                prefs[p.key] = p.value
            mem.save_preferences(prefs)
    except Exception:
        pass


async def run_second_brain(
    user_message: str,
    message_history: Optional[List[Any]] = None,
) -> tuple[str, List[Any]]:
    """
    Run the full pipeline: orchestrator (with RAG + preferences) then learning.
    Returns (response_text, updated_message_history for next turn).
    """
    deps = _get_deps()
    kwargs = {"deps": deps}
    if message_history:
        kwargs["message_history"] = message_history

    result = await orchestrator_agent.run(user_message, **kwargs)
    response_text = result.output if isinstance(result.output, str) else str(result.output)

    # Learning: extract preferences from this exchange
    await _run_learning_on_exchange(user_message, response_text)

    # Build updated history (Pydantic AI format: list of request/response parts)
    new_messages = list(result.all_messages())
    return response_text, new_messages


def run_second_brain_sync(
    user_message: str,
    message_history: Optional[List[Any]] = None,
) -> tuple[str, List[Any]]:
    """Synchronous wrapper for run_second_brain."""
    return asyncio.run(run_second_brain(user_message, message_history))
