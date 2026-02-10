from typing import TypedDict, List, Annotated
from langgraph.graph import StateGraph, END
from langgraph.graph import add_messages
import os
import pandas as pd
from dotenv import load_dotenv
from langchain_groq import ChatGroq

# Load environment variables
load_dotenv()

# ✅ USING HTTP MCP CLIENT - Real client-server communication!
from mcp_server.http_client import query_northwind_via_mcp, query_pubmed_via_mcp



# STEP 1: Define State (Data that flows through the graph)

class AgentState(TypedDict):
    """
    This is the data structure that gets passed between all nodes.
    Think of it as a shared memory that every node can read and update.
    """
    question: str  # User's original question
    route: str  # Where to route: "sql", "biomedical", or "guardrail"
    answer: str  # Final answer to show user
    source: str  # Which agent answered (for transparency)
    is_valid: bool  # Did guardrail approve the question?
    messages: Annotated[List[dict], add_messages]  # Conversation history
    citation: dict  # Citation information (PDF sources or SQL details)
    sql: str  # SQL query (for SQL agent)
    rows: object  # Query results (for SQL agent)



# STEP 2: Initialize LLM for routing

routing_llm = ChatGroq(
    model="llama-3.1-8b-instant",
    groq_api_key=os.getenv("GROQ_API_KEY"),
    temperature=0
)



# STEP 3: Define Nodes (Functions that process state)

# NODE 1: Guardrail Check (FIRST STEP)
def guardrail_check(state: AgentState) -> AgentState:
    """
    This node runs FIRST to check if the question is valid.
    
    Why: We want to reject dangerous/off-topic questions immediately
    How: Use LLM to classify if question is about SQL or Biomedical topics
    """
    question = state["question"]
    
    # Ask LLM if question is valid
    check_prompt = f"""
You are a safety checker for a business and medical Q&A system.

VALID topics:
- Business: customers, orders, products, sales, suppliers, employees, count, list, show, top
- Medical: diseases, drugs, treatments, clinical trials, symptoms, fever, health

INVALID topics:
- Weather, jokes, general knowledge, politics, sports, entertainment

Question: "{question}"

Examples:
"count number of orders" → valid (business)
"what is Lassa fever" → valid (medical)  
"what is the weather" → invalid (off-topic)

Respond with ONLY ONE WORD: valid or invalid
"""
    
    try:
        response = routing_llm.invoke(check_prompt)
        
        # Handle both string and list responses
        if isinstance(response.content, list):
            result = str(response.content[0]).strip().lower() if response.content else "invalid"
        else:
            result = response.content.strip().lower()
        
        if "valid" in result:
            is_valid = True
            print(f"✅ Guardrail: Question is VALID - '{question}'")
        else:
            is_valid = False
            print(f"🚫 Guardrail: Question is INVALID - '{question}'")
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Guardrail error: {e}")
        
        # If it's an API quota error, allow the question through (fail-open)
        if "RESOURCE_EXHAUSTED" in error_msg or "quota" in error_msg.lower():
            print(f"⚠️ API quota exhausted - allowing question through")
            is_valid = True
        else:
            # For other errors, be safe and reject
            is_valid = False
    
    return {
        **state,
        "is_valid": is_valid
    }


# NODE 2: Reject Handler (If guardrail fails)
def reject_handler(state: AgentState) -> AgentState:
    """
    This node handles rejected questions.
    
    Why: Give user a polite message instead of processing dangerous queries
    How: Return a fixed rejection message
    """
    print(f"🛑 Rejecting question: {state['question']}")
    
    return {
        **state,
        "answer": (
            "I can only help with:\n"
            "• Sales insights from the Northwind database\n"
            "• Biomedical questions from PubMed research papers\n\n"
            "Please ask a relevant question."
        ),
        "source": "guardrail",
        "route": "rejected"
    }


# NODE 3: Supervisor (Routes valid questions)
def supervisor(state: AgentState) -> AgentState:
    """
    This node decides WHERE to route the question.
    
    Why: Different questions need different data sources
    How: Use LLM to classify as SQL or Biomedical
    """
    question = state["question"]
    
    classification_prompt = f"""
You are a query router for a multi-source Q&A system.

Available data sources:
1. **SQL Database (Northwind)** - Business data: customers, orders, products, sales, employees, suppliers, categories, shippers, territories, countries, regions
2. **Biomedical Documents (PubMed)** - Medical research: clinical trials, drugs, diseases, treatments, symptoms, health

Question: "{question}"

Examples:
"how many tables in northwind" → sql (database question)
"count number of orders" → sql (business data)
"list top customers" → sql (business data)
"show me products" → sql (business data)
"count orders in country" → sql (business data)
"orders by country" → sql (business data)
"what is Lassa fever" → biomedical (medical topic)
"pneumonia treatment" → biomedical (medical topic)

Rules:
- Questions about database structure, tables, customers, orders, products, sales, employees, suppliers, countries, regions → sql
- Questions with words like: count, sum, total, top, list, show, average, max, min → sql
- Questions about diseases, drugs, treatments, clinical trials, symptoms, health → biomedical

Respond with ONLY ONE WORD: sql or biomedical
"""
    
    try:
        response = routing_llm.invoke(classification_prompt)
        
        # Handle both string and list responses
        if isinstance(response.content, list):
            raw_response = str(response.content[0]).strip().lower() if response.content else ""
        else:
            raw_response = response.content.strip().lower()
        
        if "sql" in raw_response:
            route = "sql"
        elif "biomedical" in raw_response:
            route = "biomedical"
        else:
            route = "sql"  # Default fallback
        
        print(f"🤖 Supervisor: Routing '{question}' → {route}")
    
    except Exception as e:
        print(f"❌ Supervisor error: {e}")
        # Enhanced fallback to keyword matching
        q_lower = question.lower()
        
        # SQL keywords
        sql_keywords = [
            "customer", "order", "product", "sales", "supplier", "employee",
            "table", "database", "northwind", "count", "list", "show", "top",
            "how many", "total", "sum", "average", "category", "shipper"
        ]
        
        # Medical keywords
        medical_keywords = [
            "disease", "drug", "treatment", "clinical", "trial", "symptom",
            "fever", "health", "medical", "patient", "therapy", "diagnosis"
        ]
        
        # Check for SQL keywords first
        if any(word in q_lower for word in sql_keywords):
            route = "sql"
        elif any(word in q_lower for word in medical_keywords):
            route = "biomedical"
        else:
            route = "sql"  # Default to SQL if unclear
        
        print(f"🔄 Fallback routing: '{question}' → {route}")
    
    return {
        **state,
        "route": route
    }


# NODE 4: SQL Agent (Queries Northwind database via MCP)
def sql_agent(state: AgentState) -> AgentState:
    """
    This node handles SQL questions.
    
    Why: User asked about business data
    How: Call MCP Server via HTTP → Get SQL query and results → Format response
    """
    print(f"💾 SQL Agent: Processing '{state['question']}'")
    
    # Call MCP SERVER via HTTP client (real network communication!)
    result = query_northwind_via_mcp(state["question"])
    
    # Convert rows to DataFrame for display
    rows_data = result.get("rows")
    if rows_data and isinstance(rows_data, list) and len(rows_data) > 0:
        df = pd.DataFrame(rows_data)
    else:
        df = None
    
    # Build citation
    citation = {
        "type": "sql",
        "database": "Northwind PostgreSQL",
        "query": result.get("sql"),
        "row_count": len(rows_data) if rows_data else 0
    }
    
    return {
        **state,
        "answer": result["answer"],
        "source": "northwind_sql",
        "sql": result.get("sql"),
        "rows": df,
        "citation": citation
    }


# NODE 5: Biomedical Agent (Queries PubMed via MCP)
def biomedical_agent(state: AgentState) -> AgentState:
    """
    This node handles biomedical questions.
    
    Why: User asked about medical/scientific topics
    How: Call MCP Server via HTTP → Retrieve documents → Generate answer with citations
    """
    print(f"🔬 Biomedical Agent: Processing '{state['question']}'")
    
    # Call MCP SERVER via HTTP client (real network communication!)
    result = query_pubmed_via_mcp(state["question"])
    
    # Build citation with document chunks
    chunks = result.get("chunks", [])
    print(f"🔬 DEBUG: Retrieved {len(chunks)} chunks")
    print(f"🔬 DEBUG: Chunk types: {[type(c) for c in chunks[:2]]}")
    
    # Handle chunks - they might be dicts (from HTTP) or Document objects (from direct call)
    formatted_chunks = []
    for doc in chunks[:5]:
        if isinstance(doc, dict):
            # Already a dict from HTTP serialization
            formatted_chunks.append({
                "content": doc.get("page_content", "")[:200] + "..." if len(doc.get("page_content", "")) > 200 else doc.get("page_content", ""),
                "metadata": doc.get("metadata", {})
            })
        else:
            # Document object (has .page_content attribute)
            formatted_chunks.append({
                "content": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                "metadata": doc.metadata
            })
    
    citation = {
        "type": "rag",
        "source": "PubMed Biomedical Documents",
        "chunks_retrieved": len(chunks),
        "chunks": formatted_chunks
    }
    
    print(f"🔬 DEBUG: Citation created with {len(citation.get('chunks', []))} chunks")
    print(f"🔬 DEBUG: First chunk metadata: {citation['chunks'][0]['metadata'] if citation.get('chunks') else 'No chunks'}")
    
    return {
        **state,
        "answer": result["answer"],
        "source": "pubmed_rag",
        "citation": citation
    }

# STEP 4: Build the Graph (Connect nodes with edges)

print("🔧 Building LangGraph workflow...")

# Create graph
graph = StateGraph(AgentState)

# Add all nodes
graph.add_node("guardrail_check", guardrail_check)  # First check
graph.add_node("reject_handler", reject_handler)    # If invalid
graph.add_node("supervisor", supervisor)            # Route valid questions
graph.add_node("sql_agent", sql_agent)              # Handle SQL
graph.add_node("biomedical_agent", biomedical_agent)  # Handle biomedical

# Set entry point (where the graph starts)
graph.set_entry_point("guardrail_check")  # Guardrail re-enabled with improved prompt

# EDGE 1: From guardrail_check → supervisor OR reject_handler
# This is a CONDITIONAL edge (decision based on is_valid)
graph.add_conditional_edges(
    "guardrail_check",  # From this node
    lambda state: "valid" if state.get("is_valid") else "invalid",  # Decision function
    {
        "valid": "supervisor",      # If valid → go to supervisor
        "invalid": "reject_handler"  # If invalid → reject
    }
)

# EDGE 2: From supervisor → sql_agent OR biomedical_agent
# This is a CONDITIONAL edge (decision based on route)
graph.add_conditional_edges(
    "supervisor",  # From this node
    lambda state: state["route"],  # Decision function
    {
        "sql": "sql_agent",              # If SQL → go to SQL agent
        "biomedical": "biomedical_agent"  # If biomedical → go to biomedical agent
    }
)

# EDGE 3: From agents → END
# These are SIMPLE edges (always go to END)
graph.add_edge("sql_agent", END)
graph.add_edge("biomedical_agent", END)
graph.add_edge("reject_handler", END)

print("✅ Graph structure built!")

# STEP 5: Compile graph with memory

from langgraph.checkpoint.memory import MemorySaver

memory = MemorySaver()
app = graph.compile(checkpointer=memory)

print("✅ Graph compiled with memory!")

# STEP 6: Entry point for UI

def run_supervisor(question: str, thread_id: str = "default") -> dict:
    """
    This is what the Streamlit UI calls.
    
    Args:
        question: User's question
        thread_id: Conversation thread ID
    
    Returns:
        Dictionary with answer, source, citations, etc.
    """
    config = {"configurable": {"thread_id": thread_id}}
    
    # Initialize state with is_valid=True (will be checked by guardrail)
    initial_state = {
        "question": question,
        "messages": [{"role": "user", "content": question}],
        "is_valid": True  # Default, will be updated by guardrail_check
    }
    
    result = app.invoke(initial_state, config=config)
    
    print(f"📤 Final result: {result.get('answer', 'No answer')[:100]}...")
    
    return result

print("🚀 Multi-Source Q&A Assistant ready!")
print("📊 Flow: Question → Guardrail → Supervisor → SQL/Biomedical → Response → UI")

