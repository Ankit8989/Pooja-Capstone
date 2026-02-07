"""Eval dataset: cases and evaluators for Second Brain."""
from __future__ import annotations

from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import Contains, MaxDuration

# Cases: (input query, optional expected output or criteria)
# We use Contains and MaxDuration to avoid requiring exact match; add LLMJudge for quality if desired.
SECOND_BRAIN_DATASET = Dataset(
    cases=[
        Case(
            name="factual_from_context",
            inputs="What did I write about project deadlines?",
            expected_output="deadline",
            evaluators=[Contains(value="deadline", case_sensitive=False), MaxDuration(seconds=30.0)],
        ),
        Case(
            name="helpful_greeting",
            inputs="Hello, what can you help me with?",
            expected_output=None,
            evaluators=[Contains(value="help", case_sensitive=False), MaxDuration(seconds=15.0)],
        ),
        Case(
            name="preference_ack",
            inputs="I prefer dark mode and love Italian food.",
            expected_output=None,
            evaluators=[MaxDuration(seconds=15.0)],
        ),
    ],
    evaluators=[MaxDuration(seconds=60.0)],  # default for any case
)


def get_dataset():
    return SECOND_BRAIN_DATASET
