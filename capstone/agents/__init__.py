"""Multi-agent system: researcher, synthesizer, learning, and orchestrator."""
from .deps import Deps
from .researcher_agent import researcher_agent
from .synthesizer_agent import synthesizer_agent
from .learning_agent import learning_agent
from .orchestrator import run_second_brain

__all__ = [
    "Deps",
    "researcher_agent",
    "synthesizer_agent",
    "learning_agent",
    "run_second_brain",
]
