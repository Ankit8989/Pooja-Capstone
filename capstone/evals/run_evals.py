"""Run Pydantic Evals: baseline vs RAG vs full Second Brain pipeline."""
from __future__ import annotations

import asyncio
import os
import sys

# Ensure capstone root is on path when run as script
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from config import GEMINI_API_KEY, GEMINI_MODEL
from pydantic_ai import Agent
from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import Contains, MaxDuration

# Import agents after env is set
from agents.orchestrator import run_second_brain


def _baseline_agent():
    """Simple chatbot with no RAG, no memory."""
    return Agent(
        GEMINI_MODEL,
        output_type=str,
        system_prompt="You are a helpful assistant. Answer briefly.",
    )


async def task_baseline(inputs: str) -> str:
    """Task function for baseline: no RAG, no memory."""
    agent = _baseline_agent()
    result = await agent.run(inputs)
    return result.output if isinstance(result.output, str) else str(result.output)


async def task_second_brain(inputs: str) -> str:
    """Task function for full Second Brain (RAG + memory)."""
    response, _ = await run_second_brain(inputs, message_history=None)
    return response


def run_sync(fn, *args, **kwargs):
    return asyncio.run(fn(*args, **kwargs))


def main():
    if not GEMINI_API_KEY:
        print("Set GEMINI_API_KEY in .env to run evals.")
        return

    # Seed RAG with sample content so "factual_from_context" can retrieve it
    import rag
    try:
        rag.ingest_text(
            "Project deadlines: we need to meet Q1 deadlines. The team agreed on March 15.",
            source_label="eval_seed",
        )
    except Exception:
        pass

    from evals.dataset import get_dataset
    dataset = get_dataset()

    print("Evaluating baseline (no RAG, no memory)...")
    report_baseline = dataset.evaluate_sync(task_baseline)
    report_baseline.print()

    print("\nEvaluating Second Brain (RAG + memory)...")
    report_sb = dataset.evaluate_sync(task_second_brain)
    report_sb.print()

    print("\nDone.")


if __name__ == "__main__":
    main()
