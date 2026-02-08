# Second Brain – Capstone

Multi-agent “second brain” with **Pydantic AI**, **RAG**, **memory**, **PII guardrails**, **Pydantic Evals**, **OTEL** observability, and optional **MCP**. Uses **Gemini** and runs with a **Streamlit** UI. Data is stored **locally**.

**End-to-end workflow:** See **[WORKFLOW.md](WORKFLOW.md)** for a full transcript of how input is added and how the app works from start to finish.

## Requirements

- Python 3.10+
- Anaconda (recommended) or venv
- **GEMINI_API_KEY** in `.env` (copy from `.env.example`)

## Setup (Anaconda CMD)

From your Anaconda prompt at `(base) C:\Users\Ankit\Downloads\Pooja>`:

```cmd
cd capstone
pip install -r requirements.txt
```

**If pip backtracks for a long time** (e.g. on fastmcp/mistralai/tokenizers): the project uses **pydantic-ai-slim[google]** so only the Google provider is installed. If it still hangs, try installing in two steps:

```cmd
pip install pydantic-ai-slim[google] pydantic
pip install -r requirements.txt
```

Create `capstone\.env` with your Gemini API key:

```
GEMINI_API_KEY=your_key_here
```

## Run Streamlit UI

From `(base) C:\Users\Ankit\Downloads\Pooja>`:

```cmd
cd capstone
streamlit run app.py
```

Browser will open at `http://localhost:8501`.

Or from repo root without changing directory:

```cmd
streamlit run capstone/app.py
```

## Run Evals

From `(base) C:\Users\Ankit\Downloads\Pooja>`:

```cmd
cd capstone
python evals/run_evals.py
```

## Features

- **RAG**: Ingest notes, transcripts, recipes via sidebar (paste text or upload `.txt`/`.md`). Stored in ChromaDB with sentence-transformers embeddings (local).
- **Memory**: Conversation history in session; user preferences extracted by the learning agent and saved to `data/user_preferences.json`.
- **PII guardrail**: Redacts email, phone, SSN, credit-card patterns before persisting conversation (see `guardrails.py`).
- **Multi-agent**: Researcher (RAG retrieve), Synthesizer (answer from context), Learning (extract preferences). Orchestrator runs them and returns the reply.
- **OTEL**: Tracer in `observability.py`; spans for queries (console exporter).
- **Evals**: `evals/dataset.py` and `evals/run_evals.py` compare baseline vs full pipeline.

## Project layout

```
capstone/
  app.py              # Streamlit UI
  config.py           # Paths, Gemini model, env
  guardrails.py       # PII redaction
  memory.py           # Conversation & preferences (with PII redaction on save)
  rag.py              # ChromaDB + sentence-transformers RAG
  observability.py    # OTEL tracer
  agents/
    deps.py           # Shared deps (RAG, preferences)
    researcher_agent.py
    synthesizer_agent.py
    learning_agent.py
    orchestrator.py   # run_second_brain()
  evals/
    dataset.py        # Cases & evaluators
    run_evals.py      # Run baseline + Second Brain evals
  data/               # Created at runtime (chroma_db, JSON memory/preferences)
  .env                # GEMINI_API_KEY (do not commit)
```

## MCP (Model Context Protocol)

An MCP server (`mcp_server.py`) is included and wired to the orchestrator when the `mcp` extra is installed. It exposes:

- **input_list_input_files** – list `.txt`/`.md` files in `input/`
- **input_read_input_file** – read a file from `input/` by name (e.g. `project_notes.txt`)

The agent can use these tools in addition to the RAG `retrieve` tool. The server runs as a stdio subprocess when the agent calls an MCP tool. Install with `pydantic-ai-slim[google,mcp]` and `mcp` (see `requirements.txt`).

## Optional

- Add more content under `data/` and ingest via UI or `rag.ingest_file()`.
- Add more MCP servers via `toolsets` in `agents/orchestrator.py` or a config file.
