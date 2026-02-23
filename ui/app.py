"""
ui/app.py  —  Streamlit UI for the Unified AI Assistant
Uses the new autonomous agent stack (MCP SSE + create_react_agent)
"""

import os
import sys
import streamlit as st
import uuid

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from agents.supervisor_agent import run_supervisor_sync   # ← new autonomous path

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Unified AI Assistant", layout="wide")

# ── Session state ──────────────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

# ── Header ─────────────────────────────────────────────────────────────────────
st.title("🤖 Unified AI Assistant")
st.caption("Sales (SQL via Northwind) · Biomedical (PubMed RAG) — fully autonomous agents")
st.divider()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.subheader("💬 Conversation")
    if st.button("🔄 New Conversation"):
        st.session_state.history = []
        st.session_state.thread_id = str(uuid.uuid4())
        st.rerun()
    st.caption(f"Thread: {st.session_state.thread_id[:8]}…")

    st.divider()
    st.markdown(
        "**How it works**\n\n"
        "1. Supervisor routes your question\n"
        "2. SQL agent: MCP SSE → validate → execute\n"
        "3. RAG agent: MCP SSE → retrieve → summarise\n\n"
        "_No routing is hardcoded — the LLM decides._"
    )

# ── Input ──────────────────────────────────────────────────────────────────────
question = st.text_input(
    "Ask a question (Sales or Biomedical):",
    key="question_input",
    placeholder="e.g. top 5 customers by revenue  |  symptoms of diabetes",
)

if st.button("Submit", key="submit_btn"):
    if not question.strip():
        st.warning("Please enter a question.")
    else:
        with st.spinner("🤔 Agent thinking…"):
            try:
                result = run_supervisor_sync(question, thread_id=st.session_state.thread_id)

                st.session_state.history.append({
                    "question": question,
                    "thought":  result.get("thought", ""),
                    "answer":   result.get("answer", "No answer"),
                    "source":   result.get("source", "unknown"),
                    "sql":      result.get("sql"),
                    "rows":     result.get("rows"),
                    "citation": result.get("citation"),
                })

            except ConnectionRefusedError:
                st.error(
                    "⚠️ **MCP Server not running.**\n\n"
                    "Start the servers first:\n"
                    "```\n"
                    "python mcp_server/sql_mcp_server.py   # port 8000\n"
                    "python mcp_server/rag_mcp_server.py   # port 8080\n"
                    "```"
                )
            except Exception as e:
                st.error("An error occurred")
                st.exception(e)

# ── Conversation history ───────────────────────────────────────────────────────
st.divider()
st.subheader("📜 Conversation History")

if not st.session_state.history:
    st.info("No conversation yet. Ask a question above.")
else:
    for i, entry in enumerate(reversed(st.session_state.history)):
        turn = len(st.session_state.history) - i
        with st.container():
            st.markdown(f"### 💬 Turn {turn}")
            st.markdown(f"**❓ Question:** {entry['question']}")

            if entry.get("thought"):
                st.info(f"🧠 **Supervisor Reasoning:** {entry['thought']}")

            st.markdown(f"**✅ Answer:** {entry['answer']}")
            st.markdown(f"**📍 Source:** `{entry['source']}`")

            # ── SQL details ────────────────────────────────────────────────────
            if entry["source"] == "northwind_sql":
                if entry.get("sql"):
                    with st.expander("🔍 Generated SQL"):
                        st.code(entry["sql"], language="sql")
                if entry.get("rows"):
                    import pandas as pd
                    st.markdown("**📊 Query Results:**")
                    st.dataframe(pd.DataFrame(entry["rows"]), use_container_width=True)

            # ── RAG sources ────────────────────────────────────────────────────
            elif entry["source"] == "pubmed_rag":
                citation = entry.get("citation") or {}
                chunks = citation.get("chunks", [])
                if chunks:
                    st.markdown(
                        f"**📚 Retrieved {citation.get('chunks_retrieved', len(chunks))} chunks from PubMed**"
                    )
                    for idx, chunk in enumerate(chunks, 1):
                        content = chunk.get("content", "") if isinstance(chunk, dict) else chunk
                        meta    = chunk.get("metadata", {}) if isinstance(chunk, dict) else {}
                        source  = meta.get("source", "Unknown")
                        if "/" in source or "\\" in source:
                            source = source.split("/")[-1].split("\\")[-1]
                        with st.expander(f"📄 Chunk {idx}: {source}", expanded=(idx == 1)):
                            st.markdown(content)

            st.divider()

st.caption("Built with LangGraph · LangChain · MCP (SSE) · Groq · PostgreSQL · ChromaDB")
