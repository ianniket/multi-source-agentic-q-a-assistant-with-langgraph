import os
import sys
import streamlit as st
import uuid

# Ensure project root is on PYTHONPATH
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import supervisor (router)
from langgraph_supervisor_real import run_supervisor

# Streamlit Page Config
st.set_page_config(
    page_title="Unified AI Assistant",
    layout="wide"
)

# Initialize session state for conversation history
if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

# UI Header
st.title("🤖 Unified AI Assistant")
st.caption("Sales (SQL) + Biomedical (PubMed RAG) with Conversation Memory")

st.divider()

# Sidebar for conversation controls
with st.sidebar:
    st.subheader("💬 Conversation Controls")
    if st.button("🔄 New Conversation"):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.conversation_history = []
        st.rerun()
    
    st.caption(f"Thread ID: {st.session_state.thread_id[:8]}...")

# Single Input (IMPORTANT: unique key)
question = st.text_input(
    "Ask your question (Sales or Biomedical):",
    key="unified_question_input"
)

# Submit Button
if st.button("Submit", key="submit_unified"):
    if not question.strip():
        st.warning("Please enter a question.")
    else:
        with st.spinner("Thinking..."):
            try:
                result = run_supervisor(question, thread_id=st.session_state.thread_id)
                
                # Debug: Print what we received
                print(f"🔍 Result keys: {result.keys()}")
                print(f"🔍 SQL: {result.get('sql')}")
                print(f"🔍 Rows type: {type(result.get('rows'))}")
                print(f"🔍 Rows: {result.get('rows')}")
                print(f"🔍 Citation: {result.get('citation')}")
                
                # Add to conversation history
                st.session_state.conversation_history.append({
                    "question": question,
                    "answer": result.get("answer", "No answer returned"),
                    "source": result.get("source", "unknown"),
                    "sql": result.get("sql"),
                    "rows": result.get("rows"),
                    "citation": result.get("citation")
                })

            except Exception as e:
                error_msg = str(e)
                if "RESOURCE_EXHAUSTED" in error_msg or "quota" in error_msg.lower():
                    st.error("⚠️ **API Quota Exceeded**")
                    st.warning("You've reached the Gemini API free tier limit (20 requests/day). Please wait ~1 minute and try again, or use a different API key.")
                else:
                    st.error("An error occurred")
                    st.exception(e)

# Display conversation history
st.divider()
st.subheader("📜 Conversation History")

if st.session_state.conversation_history:
    for i, entry in enumerate(reversed(st.session_state.conversation_history)):
        with st.container():
            st.markdown(f"### 💬 Turn {len(st.session_state.conversation_history) - i}")
            
            # Question
            st.markdown(f"**❓ Question:** {entry['question']}")
            
            # Answer
            st.markdown(f"**✅ Answer:** {entry['answer']}")
            
            # Source
            st.markdown(f"**📍 Source:** `{entry['source']}`")
            
            # Citation Details
            citation = entry.get('citation')
            
            # For RAG responses, show PDF sources prominently
            if entry.get('source') == 'pubmed_rag' and citation:
                if citation.get('type') == 'rag':
                    st.markdown("---")
                    st.markdown("**📚 Sources from PDFs:**")
                    st.markdown(f"*Retrieved {citation.get('chunks_retrieved', 0)} relevant chunks*")
                    
                    chunks = citation.get('chunks', [])
                    if chunks:
                        for idx, chunk in enumerate(chunks, 1):
                            pdf_name = chunk.get('metadata', {}).get('source', 'Unknown PDF')
                            # Extract just the filename from the path
                            if '\\' in pdf_name:
                                pdf_name = pdf_name.split('\\')[-1]
                            
                            with st.expander(f"📄 Source {idx}: {pdf_name}", expanded=(idx==1)):
                                st.markdown(chunk.get('content', 'No content'))
                                if chunk.get('metadata'):
                                    st.caption(f"**File:** {chunk['metadata'].get('source', 'Unknown')}")
                                    if 'page' in chunk['metadata']:
                                        st.caption(f"**Page:** {chunk['metadata']['page']}")
                    else:
                        st.warning("No citation chunks found")
            
            # For SQL, keep in expander
            elif citation and citation.get('type') == 'sql':
                with st.expander("📚 View Citation Details"):
                    st.markdown("**Database:** " + citation.get('database', 'Unknown'))
                    st.markdown(f"**Rows Retrieved:** {citation.get('row_count', 0)}")
                    if citation.get('query'):
                        st.markdown("**SQL Query:**")
                        st.code(citation['query'], language="sql")

            
            # SQL Query (always show for SQL source)
            if entry.get('source') == 'northwind_sql' and entry.get('sql'):
                st.markdown("**🔍 Generated SQL:**")
            
            # Query Results (always show if available)
            if entry.get('rows'):
                st.markdown("**📊 Query Results:**")
                st.dataframe(entry['rows'], use_container_width=True)
            
            st.divider()
else:
    st.info("No conversation history yet. Ask a question to get started!")

st.caption("Built with LangGraph + Streamlit + Gemini + PostgreSQL + ChromaDB")
