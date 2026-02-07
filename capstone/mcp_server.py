"""
MCP server for Second Brain: exposes input-folder tools (list files, read file).
Run with stdio for Pydantic AI: python mcp_server.py
"""
from __future__ import annotations

from pathlib import Path

# Default: run from capstone directory
INPUT_DIR = Path(__file__).resolve().parent / "input"


def _get_input_dir() -> Path:
    if not INPUT_DIR.is_dir():
        return Path()
    return INPUT_DIR


def list_input_files() -> list[str]:
    """List names of .txt and .md files in the Second Brain input folder."""
    folder = _get_input_dir()
    if not folder:
        return []
    out = []
    for p in sorted(folder.iterdir()):
        if p.is_file() and p.suffix.lower() in (".txt", ".md"):
            out.append(p.name)
    return out


def read_input_file(filename: str) -> str:
    """Read the contents of a file from the input folder by name (e.g. project_notes.txt)."""
    folder = _get_input_dir()
    if not folder:
        return "Input folder not found."
    path = folder / filename
    if not path.is_file() or path.suffix.lower() not in (".txt", ".md"):
        return f"File not found or not allowed: {filename}"
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return f"Error reading file: {e}"


if __name__ == "__main__":
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("Second Brain Input", json_response=True)
    mcp.tool()(list_input_files)
    mcp.tool()(read_input_file)
    mcp.run()  # stdio by default
