"""
Second Brain - Streamlit UI.
Run from Anaconda CMD: conda activate <env> && streamlit run app.py
(From capstone directory, or: streamlit run capstone/app.py from repo root)
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import streamlit as st

# Load env and ensure we can import from current dir
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from config import GEMINI_API_KEY, DATA_DIR, INPUT_DIR
import memory
import rag
from agents.orchestrator import run_second_brain
from observability import init_otel, get_tracer

# Initialize OTEL once
init_otel()


def run_async(coro):
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


st.set_page_config(page_title="Second Brain", page_icon="🧠", layout="centered")
st.title("🧠 Second Brain")
st.caption("Ask from your notes, transcripts & recipes. Memory and preferences are stored locally.")

if not GEMINI_API_KEY:
    st.error("Set GEMINI_API_KEY in `.env` to use the app.")
    st.stop()

# Session state: message history for multi-turn
if "messages" not in st.session_state:
    st.session_state.messages = []
if "history" not in st.session_state:
    st.session_state.history = []  # Pydantic AI message history
if "demo_ingested" not in st.session_state:
    st.session_state.demo_ingested = False

# Auto-ingest demo data from input/ when RAG is empty (once per session)
try:
    _count = rag.get_collection().count()
except Exception:
    _count = 0
if _count == 0 and INPUT_DIR.exists() and not st.session_state.demo_ingested:
    result = rag.ingest_folder(INPUT_DIR)
    if result["files"] > 0:
        st.session_state.demo_ingested = True
        st.toast(f"Auto-loaded {result['files']} file(s) from `input/`: {', '.join(result['names'])} — {result['chunks']} chunk(s).")

# Sidebar: ingest content
with st.sidebar:
    st.header("Add to Second Brain")
    source = st.text_input("Source label (e.g. 'Meeting 2024-01')", value="note")
    pasted = st.text_area("Paste note or transcript", height=120)
    if st.button("Ingest text"):
        if pasted.strip():
            n = rag.ingest_text(pasted.strip(), source_label=source or "pasted")
            st.success(f"Ingested {n} chunk(s).")
        else:
            st.warning("Enter some text.")
    st.divider()
    st.subheader("Upload file")
    uploaded = st.file_uploader("Text or Markdown", type=["txt", "md"])
    if uploaded:
        path = DATA_DIR / uploaded.name
        path.write_bytes(uploaded.getvalue())
        try:
            n = rag.ingest_file(path, source_label=uploaded.name)
            st.success(f"Ingested {n} chunk(s) from {uploaded.name}.")
        except Exception as e:
            st.error(str(e))
    st.divider()
    st.subheader("Demo data")
    st.caption("Files in `capstone/input/` (project_notes.txt, meeting_transcript.txt, recipe_pasta.md)")
    if st.button("Load demo data from input folder"):
        if INPUT_DIR.exists():
            result = rag.ingest_folder(INPUT_DIR)
            if result["files"] > 0:
                st.success(f"Ingested {result['files']} file(s), {result['chunks']} chunk(s): {', '.join(result['names'])}.")
            else:
                st.warning("No .txt or .md files found in input folder.")
        else:
            st.warning("Input folder not found.")
    st.divider()
    if st.button("Clear conversation (memory kept)"):
        st.session_state.messages = []
        st.session_state.history = []
        st.rerun()

# Chat
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Ask your second brain...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            tracer = get_tracer()
            with tracer.start_as_current_span("second_brain_query") as span:
                span.set_attribute("query_length", len(prompt))
                try:
                    response, new_history = run_async(
                        run_second_brain(prompt, message_history=st.session_state.history)
                    )
                    st.session_state.history = new_history
                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})
                except Exception as e:
                    st.error(str(e))
                    st.session_state.messages.append({"role": "assistant", "content": f"Error: {e}"})

# Optional: persist conversation to disk with PII redaction (on demand or periodically)
# For now we keep history only in session; preferences are saved by the learning agent.
