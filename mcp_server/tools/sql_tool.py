# mcp_server/tools/sql_tool.py
import sys
import os

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.app import setup_chain, ask_with_retry

def query_northwind(question: str) -> dict:
    """
    Pure SQL tool.
    Used by LangGraph supervisor.
    """
    # Get the chain (will be cached by Streamlit if running in Streamlit context)
    chain, system_prompt = setup_chain()
    
    # Execute query
    answer, sql, rows = ask_with_retry(chain, question)

    return {
        "answer": answer,
        "sql": sql,
        "rows": rows,
        "source": "northwind"
    }
