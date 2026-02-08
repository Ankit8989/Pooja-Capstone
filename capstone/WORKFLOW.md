# Second Brain – End-to-End Workflow Transcript

This document describes how input is added and how the app works from start to finish. It includes a **complete example** that traces one user input through the code from the UI to the final response.

---

## Complete Example: One Input Through the Code

**Example user input:**  
*"What did I write about project deadlines?"*

Assume the user has already loaded the app once (so `input/` was auto-ingested and RAG has chunks from `project_notes.txt`, `meeting_transcript.txt`, etc.). Below is the exact execution path in code.

| Step | Where | What happens in code |
|------|--------|----------------------|
| 1 | **`app.py`** ~line 111 | User types in chat and sends. `prompt = "What did I write about project deadlines?"` |
| 2 | **`app.py`** ~line 113 | `st.session_state.messages.append({"role": "user", "content": prompt})` — message stored for display. |
| 3 | **`app.py`** ~line 124–125 | `run_async(run_second_brain(prompt, message_history=st.session_state.history))` — entry into the pipeline. |
| 4 | **`agents/orchestrator.py`** `run_second_brain()` ~line 86–94 | `deps = _get_deps()` → builds `Deps(rag_search=rag.search_as_context, preferences_context=mem.get_preferences_context())`. |
| 5 | **`agents/orchestrator.py`** ~line 78 | `result = await orchestrator_agent.run(user_message, deps=deps, message_history=message_history)` — Pydantic AI sends the message to Gemini with deps and tools. |
| 6 | **Pydantic AI + Gemini** | Model receives: system prompt (with preferences text), user message, and tool definitions (`retrieve`, optional `input_*`). Model decides to call **`retrieve("project deadlines")`** (or similar query). |
| 7 | **`agents/orchestrator.py`** `retrieve()` ~line 67–69 | Tool runs: `ctx.deps.rag_search(search_query)` → i.e. **`rag.search_as_context("project deadlines")`** (or whatever query the model passed). |
| 8 | **`rag.py`** `search_as_context()` ~line 76–84 | Calls `search(query, n_results=8)` → **`get_collection().query(query_texts=[query], ...)`** (ChromaDB). Query is embedded with sentence-transformers; ChromaDB returns top 8 similar chunks. Chunks are joined into one string with "Source: …" and returned. |
| 9 | **`rag.py`** `search()` ~line 59–74 | `get_collection()` → ChromaDB client + collection; `.query()` uses the collection’s embedding function on the query, then vector similarity search. Returns list of `{content, metadata, distance}`. |
| 10 | **Back to orchestrator** | Tool result (the RAG context string, e.g. "Source: project_notes.txt\n... Key deadlines: Q1 deliverables due March 15...") is sent back to the model. |
| 11 | **Pydantic AI + Gemini** | Model receives the tool result and generates a final text answer, e.g. *"Based on your notes, you wrote that key deadlines include Q1 deliverables due March 15 and the team agreed on March 15 for the first milestone."* |
| 12 | **`agents/orchestrator.py`** ~line 79 | `response_text = result.output` (the model’s final string). |
| 13 | **`agents/orchestrator.py`** `_run_learning_on_exchange()` ~line 72–83 | `learning_agent.run("User said: ... Assistant said: ...")` → Gemini extracts preferences (if any) from the exchange; **`memory.load_preferences()`** / **`memory.save_preferences()`** in **`memory.py`** update `data/user_preferences.json`. |
| 14 | **`agents/orchestrator.py`** ~line 85–86 | `new_messages = list(result.all_messages())`; return `(response_text, new_messages)`. |
| 15 | **`app.py`** ~line 126–128 | `st.session_state.history = new_history`; `st.markdown(response)`; `st.session_state.messages.append({"role": "assistant", "content": response})`. User sees the answer in the chat. |

**Summary of code path for this example:**

- **Input:** `"What did I write about project deadlines?"`
- **UI:** `app.py` → `run_async(run_second_brain(prompt, ...))`
- **Orchestrator:** `orchestrator.py` → `run_second_brain()` → `orchestrator_agent.run(...)` with `Deps` (RAG + preferences)
- **Tool call:** Model calls `retrieve("project deadlines")` → `orchestrator.py` `retrieve()` → `rag.search_as_context()` → `rag.search()` → ChromaDB query (embedding + similarity search) → context string back to model
- **Output:** Model’s final text → `run_second_brain` returns `(response_text, new_messages)` → `app.py` updates session state and displays the response
- **Learning:** `_run_learning_on_exchange()` → `learning_agent.run()` → `memory.py` load/save preferences (if any extracted)

So the workflow doc now has both the **general flow** (sections 1–10) and this **concrete example with code locations** from input to execution to response.

---

## 1. Setup and Startup

**Config (`config.py`):**

- Loads `.env` (e.g. `GEMINI_API_KEY`).
- Sets `GOOGLE_API_KEY` from it so Pydantic AI’s `google-gla` can call Gemini.
- Defines paths:
  - **`DATA_DIR`** = `capstone/data/` (RAG DB, memory, preferences).
  - **`INPUT_DIR`** = `capstone/input/` (demo `.txt` / `.md` files).
  - **`CHROMA_PATH`** = `data/chroma_db` (ChromaDB).
  - **`MEMORY_PATH`** = `data/conversation_memory.json`.
  - **`PREFERENCES_PATH`** = `data/user_preferences.json`.

**Streamlit app (`app.py`):**

- Changes working directory to `capstone`, loads `.env`, imports orchestrator, RAG, memory, observability.
- Initializes OTEL tracer.
- Checks `GEMINI_API_KEY`; stops with an error if missing.
- Initializes session state: `messages`, `history`, `demo_ingested`.

---

## 2. How Input Is Added (Three Ways)

### 2a. Auto-ingest from `input/` on first load

**When:** App loads and the RAG collection has **zero** documents and `input/` exists.

**Flow:**

1. `app.py` calls `rag.get_collection().count()`.
2. If count is 0 and `INPUT_DIR.exists()` and `st.session_state.demo_ingested` is False:
3. It calls **`rag.ingest_folder(INPUT_DIR)`**.
4. **`rag.ingest_folder()`** (`rag.py`):
   - Scans `input/` for `.txt` and `.md`.
   - For each file, calls **`rag.ingest_file(path)`**.
5. **`rag.ingest_file()`**:
   - Reads file text.
   - Chunks by paragraphs/lines (max ~500 chars per chunk).
   - For each chunk, gets an embedding via **sentence-transformers** (local model `all-MiniLM-L6-v2`).
   - Calls **`add_documents()`** to insert into **ChromaDB** with metadata `source=<filename>`.
6. Result (e.g. file count and chunk count) is shown in a Streamlit toast; `demo_ingested` is set so it doesn’t run again in the same session.

**Demo files in `input/`:** `project_notes.txt`, `meeting_transcript.txt`, `recipe_pasta.md`.

**Example: how one input file is added and executed in code** (e.g. `project_notes.txt`):

| Step | File | What runs in code |
|------|------|-------------------|
| 1 | `app.py` | On load: `rag.get_collection().count()` → if 0, `rag.ingest_folder(INPUT_DIR)`. |
| 2 | `rag.py` | `ingest_folder(INPUT_DIR)` loops over `input/*.txt` and `*.md`, calls `ingest_file(path)` for each. |
| 3 | `rag.py` | `ingest_file(Path("input/project_notes.txt"))`: `path.read_text()` → chunks → `add_documents(documents=[...], metadatas=[{"source": "project_notes.txt"}])`. |
| 4 | `rag.py` | `add_documents()`: `get_collection()` → `coll.add(...)` — each chunk embedded (sentence-transformers) and stored in `data/chroma_db`. |
| 5 | `app.py` | Toast: "Auto-loaded 3 file(s) from input/: ... — N chunk(s)." |

So one input file flows: **`app.py`** → **`rag.ingest_folder()`** → **`rag.ingest_file()`** → **`rag.add_documents()`** → ChromaDB.

---

### 2b. Paste text + “Ingest text”

**When:** User types in the sidebar “Paste note or transcript” and clicks **“Ingest text”**.

**Flow:**

1. Streamlit reads the text and optional “Source label”.
2. Calls **`rag.ingest_text(pasted.strip(), source_label=source or "pasted")`**.
3. **`rag.ingest_text()`**:
   - Chunks the text (same logic as file chunking).
   - **`add_documents()`** → embeddings via sentence-transformers → ChromaDB with metadata `source=<source_label>`.
4. UI shows “Ingested N chunk(s).”

---

### 2c. Upload file

**When:** User selects a `.txt` or `.md` file in the sidebar file uploader.

**Flow:**

1. Streamlit writes the uploaded bytes to `DATA_DIR / uploaded.name`.
2. Calls **`rag.ingest_file(path, source_label=uploaded.name)`**.
3. Same as 2a: read → chunk → embed → **`add_documents()`** into ChromaDB.
4. UI shows “Ingested N chunk(s) from &lt;filename&gt;.”

---

### 2d. Manual “Load demo data from input folder”

**When:** User clicks **“Load demo data from input folder”** in the sidebar.

**Flow:** Same as 2a: **`rag.ingest_folder(INPUT_DIR)`** runs again and adds (or re-adds) all `.txt`/`.md` from `input/`.

---

## 3. RAG Storage (ChromaDB + Embeddings)

- **ChromaDB** is a persistent client; data lives under **`data/chroma_db`**.
- **Embeddings** are produced locally by **sentence-transformers** (`all-MiniLM-L6-v2`); no external API for embeddings.
- Each chunk is stored with:
  - Text content.
  - Metadata (at least `source`).
  - Vector from the embedding model.
- **Search:** `rag.search(query)` runs the same embedding on the query, then ChromaDB similarity search; **`search_as_context(query)`** returns the top chunks as one string for the LLM.

---

## 4. User Sends a Message in the UI

**When:** User types in the chat input and sends.

**Flow in `app.py`:**

1. Append user message to `st.session_state.messages` and render it.
2. Call **`run_async(run_second_brain(prompt, message_history=st.session_state.history))`**.
3. OTEL span `second_brain_query` is started (optional observability).
4. When the call returns, the response is shown and both `st.session_state.history` and `st.session_state.messages` are updated for the next turn.

---

## 5. Orchestrator: Full Request Flow

**Entry:** **`run_second_brain(user_message, message_history)`** in `agents/orchestrator.py`.

### 5a. Dependencies

- **`_get_deps()`** builds **`Deps`**:
  - **`rag_search`** = `rag.search_as_context` (function that takes a query string and returns RAG context string).
  - **`preferences_context`** = **`memory.get_preferences_context()`** (formatted string from `data/user_preferences.json`).

### 5b. Orchestrator agent

- **Model:** `google-gla:gemini-2.0-flash` (Gemini via Pydantic AI).
- **Tools:**
  - **`retrieve(search_query)`** – calls `ctx.deps.rag_search(search_query)` → RAG context from ChromaDB.
  - **MCP toolset** (if available): **`input_list_input_files`**, **`input_read_input_file`** (via `mcp_server.py` stdio subprocess).
- **System prompt:** Tells the model it has access to notes/transcripts/recipes via `retrieve`, optional MCP tools for the input folder, and user preferences; answer using the knowledge base and preferences.

### 5c. Run

- **`orchestrator_agent.run(user_message, deps=deps, message_history=message_history)`**.
- Model may call **`retrieve`** (and optionally MCP tools); each tool call is executed (RAG search or MCP server), and results are fed back to the model until it produces a final text answer.
- Result: **`response_text`** and **`new_messages`** (full message history for the next turn).

---

## 6. Learning Agent: Preferences

**After** the orchestrator returns:

- **`_run_learning_on_exchange(user_message, response_text)`** is called.
- It builds a string: “User said: … Assistant said: …”.
- **`learning_agent.run(prompt)`** is called (same Gemini model, different system prompt).
- **Learning agent** is configured with **structured output** `LearningOutput(preferences: list[ExtractedPreference])`.
- It extracts preferences (e.g. “prefers dark mode”, “allergic to nuts”) from the exchange.
- For each extracted preference, **`memory.update_preference(key, value)`** is used:
  - **`memory.load_preferences()`** reads `data/user_preferences.json`.
  - Dict is updated and **`memory.save_preferences(prefs)`** writes it back.
- Next time, **`get_preferences_context()`** includes these in the orchestrator’s deps so the model can use them.

---

## 7. Memory and PII Guardrails

- **Conversation memory:** Session history is kept in Streamlit state; optional persistence to disk would use **`memory.save_conversation()`** / **`memory.load_conversation()`** (paths in `config`).
- **Before saving conversation**, **`guardrails.redact_pii_in_messages(messages)`** is used:
  - **`guardrails.redact_pii()`** replaces email, phone, SSN, and credit-card patterns with `[REDACTED]`.
  - Applied to message `content` / `text` / `parts` so PII is not stored in **`data/conversation_memory.json`** (or equivalent).
- **Preferences** are stored as key–value pairs; the learning agent is instructed to avoid PII, and preferences are not passed through the same redaction pipeline (by design they are high-level, e.g. “theme”, “allergies”).

---

## 8. Response Back to the UI

- **`run_second_brain`** returns **`(response_text, new_messages)`**.
- **`app.py`**:
  - Appends the assistant message to `st.session_state.messages`.
  - Sets `st.session_state.history = new_messages`.
  - Renders the response in the chat.
- User sees the answer and can send another message; the next call uses the updated `message_history` for multi-turn context.

---

## 9. Optional: MCP Server

- **`mcp_server.py`** runs as a **stdio** subprocess when the agent uses an MCP tool.
- It exposes:
  - **`list_input_files()`** – list `.txt`/`.md` in `input/`.
  - **`read_input_file(filename)`** – read one file from `input/` by name.
- Pydantic AI connects via **`MCPServerStdio`** (in `orchestrator.py`); tools are prefixed with **`input_`** so the model sees **`input_list_input_files`** and **`input_read_input_file`**.
- This gives the model a way to list and read input files in addition to RAG search.

---

## 10. Optional: Evals and OTEL

- **Evals:** **`evals/run_evals.py`** seeds RAG (if needed), then runs a **baseline** agent (no RAG) and the **Second Brain** pipeline on a small dataset and prints a report (e.g. assertions, duration).
- **OTEL:** **`observability.py`** initializes a tracer (e.g. console exporter). **`app.py`** starts a span per query for basic observability.

---

## End-to-End Summary

1. **Setup:** Config and env; Streamlit starts; session state and OTEL initialized.
2. **Input:** Content enters RAG via (a) auto-ingest from `input/`, (b) paste + “Ingest text”, or (c) file upload; all go through chunking → sentence-transformers embeddings → ChromaDB.
3. **Query:** User message → **`run_second_brain`** → orchestrator agent (with RAG deps + preferences + retrieve tool + optional MCP) → Gemini produces answer using tools when needed.
4. **Learning:** Learning agent extracts preferences from the exchange → **memory** saves them to `data/user_preferences.json` for future turns.
5. **Guardrails:** Any conversation persisted to disk is redacted for PII via **guardrails**.
6. **Response:** Answer and updated history are returned to Streamlit and shown in the chat; the cycle repeats for the next message.

All data (RAG, preferences, conversation memory) is stored **locally** under **`capstone/data/`** (and optional conversation file as configured).
