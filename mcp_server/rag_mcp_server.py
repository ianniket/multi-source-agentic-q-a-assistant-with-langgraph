"""
mcp_server/rag_mcp_server.py

Real MCP Server (SSE protocol) for the Biomedical / PubMed RAG domain.
Exposes one tool:
  - retrieve_relevant_chunks : semantic search in ChromaDB → returns content
"""

import sys
import os
import json

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from dotenv import load_dotenv
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

from mcp.server.fastmcp import FastMCP
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

# ── Vector store ──────────────────────────────────────────────────────────────
CHROMA_DB_PATH = os.path.join(PROJECT_ROOT, "chroma_db")
embedding = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

try:
    vectorstore = Chroma(
        persist_directory=CHROMA_DB_PATH,
        embedding_function=embedding,
    )
    print(f"✅  ChromaDB loaded from {CHROMA_DB_PATH}")
except Exception as e:
    print(f"❌  ChromaDB load failed: {e}")
    vectorstore = None

# ── MCP Server ────────────────────────────────────────────────────────────────
# host/port go in the constructor (not in .run()) for FastMCP >= 1.2
mcp = FastMCP("pubmed-rag-server", host="127.0.0.1", port=8080)


@mcp.tool()
def retrieve_relevant_chunks(messages: str) -> str:
    """
    Retrieve relevant biomedical chunks from the PubMed ChromaDB vector store.
    Input: a natural-language question (messages).
    Returns: JSON with 'content' (list of text chunks) and 'metadata'.
    """
    if not vectorstore:
        return json.dumps({
            "content": [],
            "metadata": [],
            "error": "ChromaDB not available.",
        })

    docs = vectorstore.similarity_search(messages, k=6)

    content = []
    metadata = []
    for doc in docs:
        content.append(doc.page_content)
        metadata.append(doc.metadata)

    return json.dumps({
        "content": content,
        "metadata": metadata,
        "total": len(docs),
    })


if __name__ == "__main__":
    print("=" * 55)
    print("🚀  PubMed RAG MCP Server (SSE)")
    print("     http://localhost:8080/sse")
    print("     Tools: retrieve_relevant_chunks")
    print("=" * 55)
    mcp.run(transport="sse")
