"""RAG: local vector store for notes, transcripts, recipes. Uses ChromaDB + sentence-transformers."""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import List, Optional

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

from config import CHROMA_PATH, EMBEDDING_MODEL


def get_client():
    """ChromaDB client with persistent local storage."""
    return chromadb.PersistentClient(
        path=CHROMA_PATH,
        settings=Settings(anonymized_telemetry=False),
    )


def get_embedding_function():
    """Sentence-transformers embedding function (runs locally)."""
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL,
    )


COLLECTION_NAME = "second_brain"


def get_collection():
    """Get or create the main RAG collection."""
    client = get_client()
    ef = get_embedding_function()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
        metadata={"description": "Notes, transcripts, recipes"},
    )


def add_documents(
    documents: List[str],
    metadatas: Optional[List[dict]] = None,
    ids: Optional[List[str]] = None,
) -> None:
    """Add documents to the vector store. Each item in documents is one chunk."""
    coll = get_collection()
    if metadatas is None:
        metadatas = [{}] * len(documents)
    if ids is None:
        ids = [str(uuid.uuid4()) for _ in documents]
    if len(metadatas) != len(documents):
        metadatas = [metadatas[0] if metadatas else {}] * len(documents)
    coll.add(documents=documents, metadatas=metadatas, ids=ids)


def search(query: str, n_results: int = 8) -> List[dict]:
    """Semantic search over stored content. Returns list of {content, metadata, distance}."""
    coll = get_collection()
    result = coll.query(
        query_texts=[query],
        n_results=min(n_results, coll.count() or 1),
        include=["documents", "metadatas", "distances"],
    )
    out = []
    if result["documents"] and result["documents"][0]:
        for i, doc in enumerate(result["documents"][0]):
            meta = (result["metadatas"][0][i]) if result["metadatas"] and result["metadatas"][0] else {}
            dist = (result["distances"][0][i]) if result.get("distances") and result["distances"][0] else None
            out.append({"content": doc, "metadata": meta, "distance": dist})
    return out


def search_as_context(query: str, n_results: int = 8, separator: str = "\n\n---\n\n") -> str:
    """Return retrieved chunks as a single context string for the LLM."""
    hits = search(query, n_results=n_results)
    if not hits:
        return ""
    return separator.join(
        f"Source: {h.get('metadata', {}).get('source', 'note')}\n{h['content']}"
        for h in hits
    )


def ingest_file(file_path: Path, source_label: Optional[str] = None) -> int:
    """
    Ingest a text/markdown file: split into chunks (by paragraphs/sections) and add to RAG.
    Returns number of chunks added.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(str(path))
    text = path.read_text(encoding="utf-8", errors="replace")
    source = source_label or path.name
    # Simple chunking: split by double newline or by lines (max ~500 chars per chunk)
    chunks = []
    current = []
    current_len = 0
    max_chunk = 500
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            if current:
                chunks.append("\n".join(current))
                current = []
                current_len = 0
            continue
        if current_len + len(line) + 1 > max_chunk and current:
            chunks.append("\n".join(current))
            current = [line]
            current_len = len(line)
        else:
            current.append(line)
            current_len += len(line) + 1
    if current:
        chunks.append("\n".join(current))
    if not chunks:
        chunks = [text[:2000]] if text else []
    add_documents(
        documents=chunks,
        metadatas=[{"source": source}] * len(chunks),
    )
    return len(chunks)


def ingest_folder(folder_path: Path, extensions: tuple = (".txt", ".md")) -> dict:
    """
    Ingest all .txt and .md files from a folder into RAG.
    Returns dict: { "files": count, "chunks": total_chunks, "names": [file names] }.
    """
    folder = Path(folder_path)
    if not folder.is_dir():
        return {"files": 0, "chunks": 0, "names": []}
    total_chunks = 0
    names = []
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.suffix.lower() in extensions:
            try:
                n = ingest_file(path, source_label=path.name)
                total_chunks += n
                names.append(path.name)
            except Exception:
                pass
    return {"files": len(names), "chunks": total_chunks, "names": names}


def ingest_text(text: str, source_label: str = "pasted") -> int:
    """Ingest raw text (e.g. pasted note or transcript). Returns number of chunks added."""
    chunks = []
    current = []
    current_len = 0
    max_chunk = 500
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            if current:
                chunks.append("\n".join(current))
                current = []
                current_len = 0
            continue
        if current_len + len(line) + 1 > max_chunk and current:
            chunks.append("\n".join(current))
            current = [line]
            current_len = len(line)
        else:
            current.append(line)
            current_len += len(line) + 1
    if current:
        chunks.append("\n".join(current))
    if not chunks:
        chunks = [text[:2000]] if text else []
    add_documents(
        documents=chunks,
        metadatas=[{"source": source_label}] * len(chunks),
    )
    return len(chunks)
