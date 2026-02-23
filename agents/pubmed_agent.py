"""
agents/pubmed_agent.py

Autonomous Biomedical RAG agent that:
1. Connects to the PubMed MCP server (SSE) on port 8080
2. Uses RAG_content tool (wraps retrieve_relevant_chunks from the MCP server)
3. Uses create_react_agent — LLM decides how to retrieve and summarise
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
from pydantic import BaseModel, Field

# Module-level checkpointer — persists across calls, keyed by thread_id
_rag_memory = MemorySaver()

# ── Prompt ────────────────────────────────────────────────────────────────────
PUBMED_PROMPT = """
You are a biomedical information retrieval agent.

You will receive a user question about biomedical topics.
Your task is to retrieve and summarise relevant information from PubMed.

MANDATORY WORKFLOW (execute ONCE only):
STEP 1 — Call RAG_content with the user's question.
STEP 2 — Read the returned content and provide a clear, concise summary. STOP.

CRITICAL RULES:
- Call RAG_content EXACTLY ONCE.
- Summarise the retrieved content clearly.
- Do NOT call RAG_content more than once.
- Do NOT ask follow-up questions.
- The task is complete after the summary.
"""

# ── Input schema ──────────────────────────────────────────────────────────────
class RAGInput(BaseModel):
    messages: str = Field(description="The question to retrieve relevant PubMed chunks for")


# ── Tool factory ──────────────────────────────────────────────────────────────
async def _create_langchain_tools(session: ClientSession):
    """
    Wrap the MCP retrieve_relevant_chunks tool as a LangChain StructuredTool
    named RAG_content (matching the prompt).
    """

    async def RAG_content_func(messages: str) -> str:
        tool_result = await session.call_tool(
            "retrieve_relevant_chunks", {"messages": messages}
        )
        raw = tool_result.content[0].text if tool_result.content else "{}"
        data = json.loads(raw)

        # Flatten content list into readable text
        chunks = data.get("content", [])
        combined = "\n\n---\n\n".join(chunks) if chunks else "No relevant content found."
        return combined

    rag_tool = StructuredTool.from_function(
        coroutine=RAG_content_func,
        name="RAG_content",
        description="Retrieves relevant biomedical literature from PubMed vector store",
        args_schema=RAGInput,
    )
    return [rag_tool]


# ── Public entry point ────────────────────────────────────────────────────────
async def run_pubmed_agent(question: str, thread_id: str = "default") -> dict:
    """
    Fully autonomous Biomedical RAG agent.
    Connects to MCP SSE server, wraps the retrieval tool, lets LLM summarise.
    Returns a dict with keys: answer, chunks, source.
    """
    async with sse_client("http://127.0.0.1:8080/sse") as (read, write):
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
                prompt=PUBMED_PROMPT,
                checkpointer=_rag_memory,   # ← persistent memory
            )

            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=question)]},
                config={"configurable": {"thread_id": thread_id}},
            )

    messages = result.get("messages", [])
    answer = ""
    chunks = []

    # Last non-tool AI message = final answer
    for msg in reversed(messages):
        if hasattr(msg, "content") and msg.content and not hasattr(msg, "tool_calls"):
            answer = msg.content
            break

    # Collect chunks from tool messages
    for msg in messages:
        if hasattr(msg, "content") and isinstance(msg.content, str):
            if "---" in msg.content:          # delimiter used in RAG_content_func
                chunks = msg.content.split("\n\n---\n\n")
                break

    return {
        "answer": answer or "No answer generated.",
        "source": "pubmed_rag",
        "chunks": chunks,
        "citation": {
            "type": "rag",
            "chunks": [{"content": c, "metadata": {}} for c in chunks],
            "chunks_retrieved": len(chunks),
        },
    }


if __name__ == "__main__":
    result = asyncio.run(run_pubmed_agent("What is the role of dopamine in Parkinson's disease?"))
    print(result["answer"])
