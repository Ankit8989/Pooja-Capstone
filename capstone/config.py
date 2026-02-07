"""Configuration for Second Brain capstone."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Paths - store everything locally
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Vector store for RAG (ChromaDB persists here)
CHROMA_PATH = str(DATA_DIR / "chroma_db")

# Demo data: folder of .txt / .md files to auto-ingest on first run
INPUT_DIR = BASE_DIR / "input"

# Conversation memory and user preferences (JSON files)
MEMORY_PATH = DATA_DIR / "conversation_memory.json"
PREFERENCES_PATH = DATA_DIR / "user_preferences.json"

# Gemini (Pydantic AI google-gla expects GOOGLE_API_KEY)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")
if GEMINI_API_KEY:
    os.environ.setdefault("GOOGLE_API_KEY", GEMINI_API_KEY)
GEMINI_MODEL = "google-gla:gemini-2.0-flash"

# Embedding model for local RAG (sentence-transformers)
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# PII patterns for guardrail (basic regex)
PII_PATTERNS = ["email", "phone", "ssn", "credit_card"]
