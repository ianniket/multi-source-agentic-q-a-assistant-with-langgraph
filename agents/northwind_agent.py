"""
agents/northwind_agent.py

Autonomous SQL agent that:
1. Connects to the Northwind MCP server (SSE) on port 8000
2. Discovers tools dynamically (validate_sql, execute_sql)
3. Uses create_react_agent — the LLM itself decides the tool-call sequence
"""

import os
import sys
import asyncio
import json
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env", override=True)

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from langchain_core.tools import StructuredTool
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from mcp.client.session import ClientSession
from mcp.client.sse import sse_client
from pydantic import BaseModel, Field, create_model
from typing import Any, Dict

# Module-level checkpointer — persists across calls, keyed by thread_id
_sql_memory = MemorySaver()

# ── Prompt ────────────────────────────────────────────────────────────────────
NORTHWIND_PROMPT = """
You are a structured data agent for the Northwind sales database (PostgreSQL).

You have access to these tools:
  - validate_sql   : checks whether a SQL SELECT query is safe
  - execute_sql    : runs the validated SQL and returns results

MANDATORY WORKFLOW (execute ONCE only):
1. Write a correct PostgreSQL SELECT query for the user's question.
2. Call validate_sql with that query.
3. If validation passes, call execute_sql with that same query.
4. Return the answer from execute_sql. STOP.

Rules:
- Only use SELECT queries.
- Do NOT call execute_sql without calling validate_sql first.
- Do NOT retry after a successful execution.
- Return ONLY the final natural-language answer.
"""

# ── Helpers ───────────────────────────────────────────────────────────────────
def _build_args_schema(tool_name: str, input_schema: Dict[str, Any]) -> type[BaseModel]:
    if not input_schema or "properties" not in input_schema:
        return create_model(f"{tool_name}_Input")

    props = input_schema.get("properties", {})
    required = set(input_schema.get("required", []))
    fields = {}
    for fname, fschema in props.items():
        desc = fschema.get("description", "")
        if fname in required:
            fields[fname] = (str, Field(..., description=desc))
        else:
            fields[fname] = (str, Field(None, description=desc))
    return create_model(f"{tool_name}_Input", **fields)


async def _create_langchain_tools(session: ClientSession):
    """Discover tools from MCP server and wrap as LangChain StructuredTools."""
    response = await session.list_tools()

    tools = []
    for mcp_tool in response.tools:
        def _make_func(name: str):
            async def _call(**kwargs):
                result = await session.call_tool(name, kwargs)
                if result.content:
                    c = result.content[0]
                    return c.text if hasattr(c, "text") else str(c)
                return ""
            return _call

        schema = mcp_tool.inputSchema if hasattr(mcp_tool, "inputSchema") else {}
        args_schema = _build_args_schema(mcp_tool.name, schema)

        tools.append(
            StructuredTool.from_function(
                coroutine=_make_func(mcp_tool.name),
                name=mcp_tool.name,
                description=mcp_tool.description or "",
                args_schema=args_schema,
            )
        )
    return tools


# ── Public entry point ────────────────────────────────────────────────────────
async def run_northwind_agent(question: str, thread_id: str = "default") -> dict:
    """
    Fully autonomous SQL agent.
    Connects to MCP SSE server, discovers tools, lets the LLM decide the sequence.
    Returns a dict with keys: answer, sql, rows, source.
    """
    async with sse_client("http://127.0.0.1:8000/sse") as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await _create_langchain_tools(session)

            agent = create_react_agent(
                model=ChatGroq(
                    model="llama-3.3-70b-versatile",
                    groq_api_key=os.getenv("GROQ_API_KEY"),
                    temperature=0.0,
                    max_retries=2,
                ),
                tools=tools,
                prompt=NORTHWIND_PROMPT,
                checkpointer=_sql_memory,   # ← persistent memory
            )

            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=question)]},
                config={"configurable": {"thread_id": thread_id}},
            )

    # Extract the last AI message as the answer
    messages = result.get("messages", [])
    answer = ""
    sql = None
    rows = []

    for msg in reversed(messages):
        if hasattr(msg, "content") and msg.content and not hasattr(msg, "tool_calls"):
            answer = msg.content
            break

    # Try to parse sql/rows from tool outputs
    for msg in messages:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            try:
                data = json.loads(msg.content)
                if "sql" in data:
                    sql = data.get("sql")
                    rows = data.get("rows", [])
                    break
            except Exception:
                pass

    return {
        "answer": answer or "No answer generated.",
        "sql": sql,
        "rows": rows,
        "source": "northwind_sql",
        "citation": {"type": "sql", "query": sql},
    }


if __name__ == "__main__":
    result = asyncio.run(run_northwind_agent("top 3 products by total orders"))
    print(result["answer"])
