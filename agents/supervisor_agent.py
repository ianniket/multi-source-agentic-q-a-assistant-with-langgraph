"""
agents/supervisor_agent.py

Top-level supervisor that:
1. Uses an LLM to classify the question as "sql" or "biomedical" (or "invalid")
2. Delegates to the appropriate autonomous agent
3. Returns a unified result dict

Nothing is hardcoded about tool names — routing is the only decision here.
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
from agents.northwind_agent import run_northwind_agent
from agents.pubmed_agent import run_pubmed_agent

# ── Routing LLM ───────────────────────────────────────────────────────────────
_router_llm = ChatGroq(
    model="llama-3.1-8b-instant",          # small fast model for routing only
    groq_api_key=os.getenv("GROQ_API_KEY"),
    temperature=0,
    max_retries=2,
)

ROUTER_PROMPT = """
You are a guardrail and router for a two-domain AI assistant.

Your job:
1. First decide if the question is valid for this system.
   Valid topics: Business / Sales data (Northwind orders, products, customers, revenue),
                 Biomedical research (diseases, drugs, clinical trials, PubMed literature).
   Invalid:  weather, sports, jokes, general knowledge, coding, etc.

2. If valid, pick the right domain: "sql" or "biomedical".

Respond with ONLY valid JSON, nothing else:
{{
  "valid": true or false,
  "domain": "sql" | "biomedical" | null,
  "thought": "one-sentence reasoning"
}}

Question: "{question}"
"""


def _classify(question: str) -> dict:
    """Call the small LLM to route the query."""
    raw = _router_llm.invoke(ROUTER_PROMPT.format(question=question)).content
    try:
        return json.loads(raw.replace("```json", "").replace("```", "").strip())
    except Exception:
        # Fail-open to SQL on parse error
        return {"valid": True, "domain": "sql", "thought": "Parse error – defaulting to SQL."}


async def run_supervisor(question: str, thread_id: str = "default") -> dict:
    """
    Main entry point for the UI.
    Routes to northwind_agent or pubmed_agent autonomously.
    """
    classification = _classify(question)

    if not classification.get("valid", True):
        return {
            "answer": "I can only help with Sales/Business insights or Biomedical research questions.",
            "source": "guardrail",
            "thought": classification.get("thought", ""),
            "sql": None,
            "rows": None,
            "citation": None,
        }

    domain = classification.get("domain", "sql")
    thought = classification.get("thought", "")

    if domain == "biomedical":
        result = await run_pubmed_agent(question, thread_id=thread_id)
    else:
        result = await run_northwind_agent(question, thread_id=thread_id)

    result["thought"] = thought
    return result


def run_supervisor_sync(question: str, thread_id: str = "default") -> dict:
    """Synchronous wrapper — called by the Streamlit UI."""
    return asyncio.run(run_supervisor(question, thread_id=thread_id))


if __name__ == "__main__":
    q = "What are the top 5 products by revenue?"
    r = run_supervisor_sync(q)
    print(r["answer"])
