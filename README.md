# 🤖 Multi-Source Agentic Q&A Assistant

A **production-ready agentic chatbot** that intelligently routes queries between **PubMed clinical trial documents (RAG)** and the **Northwind relational database (SQL)**, with guardrails, conversation memory, citations, and error recovery.

Built with **LangGraph** · **FastMCP (SSE)** · **Groq (Llama 3.3-70b)** · **ChromaDB** · **PostgreSQL** · **Streamlit**

---

## 🏗️ Architecture

![Architecture Diagram](architecture_diagram.png)

```
User ──► Streamlit UI (thread_id per conversation)
              │
              ▼
     Supervisor Agent  ◄── LLM Guardrail + Router
      (llama-3.1-8b)
         │         │
    sql route   biomedical route
         │         │
         ▼         ▼
   SQL Agent    RAG Agent          ← create_react_agent + MemorySaver
       │              │
       ▼              ▼
  MCP SSE         MCP SSE
  :8000/sse       :8080/sse
  [validate_sql]  [retrieve_relevant_chunks]
  [execute_sql]
       │              │
       ▼              ▼
  PostgreSQL      ChromaDB
  (Northwind)     (PubMed)
```

---

## ✅ Features

| Feature | Implementation |
|---|---|
| **MCP Server (FastMCP SSE)** | `mcp_server/sql_mcp_server.py` (port 8000) + `rag_mcp_server.py` (port 8080) |
| **Autonomous SQL Agent** | `agents/northwind_agent.py` — tools discovered dynamically via `session.list_tools()` |
| **Autonomous RAG Agent** | `agents/pubmed_agent.py` — LLM calls RAG_content tool and summarises |
| **Supervisor + Guardrails** | `agents/supervisor_agent.py` — LLM classifies then routes; rejects off-topic queries |
| **Conversation Memory** | `MemorySaver` (module-level) + `thread_id` scoping — persists across turns |
| **Source Citations** | SQL: shows generated query + result table · RAG: shows retrieved chunks |
| **SQL Error Recovery** | `validate_sql` before `execute_sql` — catches unsafe/invalid queries |
| **RAG Failure Handling** | Returns graceful message if ChromaDB unavailable or no chunks found |
| **Streamlit UI** | `ui/app.py` — new conversation per "Reset", thread_id managed in session state |

---

## 🚀 Setup & Usage

### 1. Environment
```powershell
# Activate virtual environment
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure `.env`
```
GROQ_API_KEY=your_groq_api_key
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=northwind
CHROMA_DB_PATH=chroma_db
```

### 3. Build the Vector Index (first-time only)

> `chroma_db/` is excluded from git (it's a large binary file). Build it locally once before running:

```powershell
python mcp_server/rag_mcp_server.py --build-index
```

Or if the server auto-builds on first run, just proceed to Step 4 — it will create `chroma_db/` automatically.

### 4. Start (3 terminals)

**Terminal 1 — SQL MCP Server**
```powershell
python mcp_server/sql_mcp_server.py
# → Northwind SQL tools on http://127.0.0.1:8000/sse
```

**Terminal 2 — RAG MCP Server**
```powershell
python mcp_server/rag_mcp_server.py
# → PubMed RAG tools on http://127.0.0.1:8080/sse
```

**Terminal 3 — Streamlit UI**
```powershell
streamlit run ui/app.py
```

Then open **http://localhost:8501** in your browser.

---

## 🧪 Sample Queries

### SQL (Northwind)
- *"Top 5 customers by total order value?"*
- *"Which product category had the highest revenue?"*
- *"Count orders shipped to Germany in 1997."*

### Biomedical (PubMed RAG)
- *"What were the outcomes of the clinical trial for drug X?"*
- *"Describe the symptoms of Lassa fever."*
- *"How many PK samples were collected in the study?"*

### Off-topic (will be rejected by guardrail)
- *"What's the weather today?"*
- *"Tell me a joke."*

---

## 📁 Project Structure

```
multi_source_agent/
├── agents/
│   ├── northwind_agent.py   ← SQL agent (MCP SSE client + create_react_agent)
│   ├── pubmed_agent.py      ← RAG agent (MCP SSE client + create_react_agent)
│   └── supervisor_agent.py  ← Guardrail + router (delegates to sub-agents)
├── mcp_server/
│   ├── sql_mcp_server.py    ← FastMCP SSE server, port 8000 (validate_sql, execute_sql)
│   └── rag_mcp_server.py    ← FastMCP SSE server, port 8080 (retrieve_relevant_chunks)
├── backend/
│   ├── app.py               ← SQL chain helpers (used by sql_mcp_server)
│   ├── biomedical_adapter.py← ChromaDB RAG adapter (used by rag_mcp_server)
│   └── db_connect.py        ← PostgreSQL connection
├── ui/
│   └── app.py               ← Streamlit chat interface
├── chroma_db/               ← Pre-built PubMed vector index (gitignored — generated on first run)
├── architecture_diagram.png ← System architecture diagram
├── requirements.txt
└── .env
```

---

## 🔄 How Memory Works

Each conversation in the UI gets a unique `thread_id` (UUID). This is passed all the way through:

```
UI (thread_id) → supervisor_agent → northwind_agent / pubmed_agent
                                          ↓
                              create_react_agent(checkpointer=MemorySaver)
                              config={"configurable": {"thread_id": thread_id}}
```

The `MemorySaver` stores the entire message history per thread. On the next question in the same session, the agent loads prior context automatically — enabling follow-up questions without re-stating context.

Click **"🔄 New Conversation"** in the sidebar to start a fresh thread.

---

**Built as part of the Multi-Source Agent Capstone (CAP005) — LangGraph + MCP + RAG + SQL**
