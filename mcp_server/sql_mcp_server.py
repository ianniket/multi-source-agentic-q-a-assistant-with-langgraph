"""
mcp_server/sql_mcp_server.py

Real MCP Server (SSE protocol) for the Northwind SQL domain.
Exposes two tools:
  - validate_sql  : checks safety of a SELECT query
  - execute_sql   : runs the query and returns rows + a natural-language answer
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
from langchain_community.utilities import SQLDatabase
from langchain_groq import ChatGroq
from sqlalchemy import text

# ── DB connection ─────────────────────────────────────────────────────────────
DB_URI = (
    f"postgresql+psycopg2://{os.getenv('DB_USER', 'postgres')}:"
    f"{os.getenv('DB_PASSWORD', 'root123')}@"
    f"{os.getenv('DB_HOST', 'localhost')}:"
    f"{os.getenv('DB_PORT', '5432')}/"
    f"{os.getenv('DB_NAME', 'northwind')}"
)

db = SQLDatabase.from_uri(DB_URI)
engine = db._engine

# ── LLM for natural-language answer ──────────────────────────────────────────
llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    groq_api_key=os.getenv("GROQ_API_KEY"),
    temperature=0,
    max_retries=2,
)

# ── MCP Server ────────────────────────────────────────────────────────────────
# host/port go in the constructor (not in .run()) for FastMCP >= 1.2
mcp = FastMCP("northwind-sql-server", host="127.0.0.1", port=8000)


@mcp.tool()
def validate_sql(sql: str) -> str:
    """
    Validate that a SQL query is safe (SELECT-only, no destructive keywords).
    Returns 'valid' or raises an error message.
    """
    sql_lower = sql.strip().lower()
    forbidden = ["drop", "delete", "update", "insert", "alter", "truncate", "create"]
    for word in forbidden:
        if word in sql_lower:
            return json.dumps({"valid": False, "reason": f"Forbidden keyword: '{word}'"})
    if not sql_lower.startswith("select"):
        return json.dumps({"valid": False, "reason": "Only SELECT queries are allowed."})
    return json.dumps({"valid": True, "reason": "Query is safe."})


@mcp.tool()
def execute_sql(sql: str) -> str:
    """
    Execute a validated SELECT SQL query against the Northwind PostgreSQL database.
    Returns the result rows as JSON and a natural-language summary.
    """
    # Clean up common LLM artifacts
    sql = sql.replace("```sql", "").replace("```", "").strip()
    if not sql.lower().startswith("select"):
        pos = sql.lower().find("select")
        if pos != -1:
            sql = sql[pos:]

    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            columns = list(result.keys())
            rows = [dict(zip(columns, row)) for row in result.fetchall()]

        # Ask the LLM to narrate the result
        rows_preview = json.dumps(rows[:20], default=str)
        summary_prompt = (
            f"SQL Query:\n{sql}\n\n"
            f"Results ({len(rows)} rows):\n{rows_preview}\n\n"
            "Write a clear, concise answer in plain English summarising these results."
        )
        narrative = llm.invoke(summary_prompt).content

        return json.dumps({
            "answer": narrative,
            "sql": sql,
            "rows": rows,
            "row_count": len(rows),
            "source": "northwind_sql",
        }, default=str)

    except Exception as e:
        return json.dumps({"error": str(e), "sql": sql})


if __name__ == "__main__":
    print("=" * 55)
    print("🚀  Northwind SQL MCP Server (SSE)")
    print("     http://localhost:8000/sse")
    print("     Tools: validate_sql, execute_sql")
    print("=" * 55)
    mcp.run(transport="sse")
