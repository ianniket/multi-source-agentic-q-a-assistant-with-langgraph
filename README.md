# 🤖 Multi-Source Agentic Q&A Assistant

A production-ready agentic chatbot that intelligently routes queries between **PubMed clinical trial documents (RAG)** and the **Northwind relational database (SQL)**. Built with **LangGraph**, **Groq (Llama 3.1)**, and a custom **MCP (Model Context Protocol)** server exposed over **HTTP (FastAPI)**.

---

## 🏗️ Architecture Diagram

```mermaid
graph TD
    User((User)) --> UI[Streamlit UI]
    UI --> LG[LangGraph Workflow]
    
    subgraph LangGraph_Orchestration
        LG --> GR[Guardrail Node]
        GR -- Valid --> SV[Supervisor Node]
        GR -- Invalid --> End[End]
        
        SV -- SQL Inquiry --> SQLA[SQL Agent Node]
        SV -- Bio Inquiry --> BioA[Biomedical Agent Node]
        
        SQLA --> MCP_C[MCP HTTP Client]
        BioA --> MCP_C
    end
    
    subgraph MCP_Server_Process
        MCP_C -- HTTP Post --> MS[MCP HTTP Server]
        MS --> ST[SQL Tool]
        MS --> RT[RAG Tool]
    end
    
    ST --> DB[(Northwind SQL)]
    RT --> VS[(PubMed ChromaDB)]
    
    SQLA --> Resp[Response Aggregator]
    BioA --> Resp
    Resp --> UI
```

---

## 🌟 Key Features

- **Intelligent Routing:** Dynamically chooses between SQL and RAG based on query intent.
- **MCP over HTTP:** Uses a decoupled client-server architecture with a FastAPI server.
- **Self-Healing SQL:** Automatically reformulates and retries failed SQL queries.
- **Multimodal Citations:** Shows exact SQL code for database queries and PDF snippets for RAG.
- **Guardrails:** Prevents off-topic or inappropriate interactions.
- **Memory:** Remembers previous turns for context-aware follow-up questions.

---

## 🚀 Setup & Usage Instructions

### **1. Environment Setup**
```powershell
# Activate virtual environment
.\venv\Scripts\activate

# Install dependencies (if not already done)
pip install -r requirements.txt
```

### **2. Start the Application (Recommended)**
The easiest way to start both the MCP Server and the UI is using the provided PowerShell script:
```powershell
.\start_with_mcp.ps1
```

### **3. Start Manually (Optional)**
If you prefer to run processes in separate terminals:

**Terminal 1 (MCP Server):**
```powershell
python mcp_server/http_server.py
```

**Terminal 2 (Streamlit UI):**
```powershell
streamlit run ui/app.py
```

---

## 🧪 Sample Queries to Try

### **SQL (Northwind)**
- *"Count the total number of orders from the USA."*
- *"Who are the top 5 customers by order volume?"*
- *"List all products in the 'Seafood' category."*

### **Biomedical (RAG)**
- *"What are the common symptoms of Lassa Fever?"*
- *"Summarize the clinical trial results for drug X."*
- *"How many PK samples were collected in the study?"*

---

## 📁 Project Structure

- `backend/`: Core logic for SQL and RAG adapters.
- `mcp_server/`: MCP HTTP server (FastAPI) and client.
- `ui/`: Streamlit frontend code.
- `langgraph_supervisor_real.py`: The main orchestration workflow.
- `.env`: API Keys and Database credentials.

---

## ✅ Completed Deliverables

-  Extended Python environment with LangGraph and MCP HTTP server.
-  Working MCP server exposing both data sources.
-  Supervisor agent with routing logic.
-  Guardrail, SQL, and RAG nodes.
-  Conversation memory and state persistence.
-  Citation system for transparency.
-  Robust error handling and recovery.

---

**Built as part of the Multi-Source Agent Capstone Project.**
