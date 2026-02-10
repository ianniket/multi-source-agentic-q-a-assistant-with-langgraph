# mcp_server/tools/rag_tool.py

import sys
import os

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.biomedical_adapter import answer_biomedical_question

def query_pubmed(question: str) -> dict:
    """
    Pure RAG tool.
    Serializes Document objects to dicts for HTTP/JSON compatibility.
    """
    result = answer_biomedical_question(question)
    
    # Serialize Document objects to dicts for HTTP/JSON compatibility
    chunks = result.get("chunks", [])
    serialized_chunks = []
    
    for chunk in chunks:
        # Check if it's a Document object (has page_content attribute)
        if hasattr(chunk, 'page_content'):
            serialized_chunks.append({
                "page_content": chunk.page_content,
                "metadata": chunk.metadata if hasattr(chunk, 'metadata') else {}
            })
        else:
            # Already a dict
            serialized_chunks.append(chunk)
    
    return {
        "answer": result["answer"],
        "source": "pubmed_rag",
        "chunks": serialized_chunks
    }
