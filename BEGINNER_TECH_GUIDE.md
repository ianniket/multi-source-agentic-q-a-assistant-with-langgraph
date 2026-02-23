# 🧪 Beginner's Tech Guide: FastMCP, HTTP, and LangGraph

Welcome! If you feel like you have "no idea" how this magic works, don't worry. This guide breaks down the complex terms into simple, real-world ideas.

---

## 1. What is FastMCP? (The "Easy Toy Box")

Imagine you have a big box of specialized toys (Tools): 
- One toy can "Query a Database" (the SQL tool).
- One toy can "Search through PDFs" (the RAG tool).

In the old days, you had to write hundreds of lines of code to make these toys work together. **FastMCP** is a library that makes it super easy. It's like a special power-strip where you just plug your tools in, and it automatically makes them ready for an AI agent to use.

**In our code:** We use FastMCP inside `mcp_server/http_server.py`. It "hosts" our tools so the AI can find them easily.

---

## 2. What is HTTP MCP? (The "Internet Phone Call")

MCP (Model Context Protocol) is usually very shy—it likes to stay inside one terminal window. But a professional app (like ours) has a **UI (User Interface)** in one window and a **Server** in another. They need to "talk" to each other.

**HTTP** is the language of the internet. By using **HTTP MCP**, we basically gave our tools a "Phone Number" (an IP address like `http://localhost:8000`).
- When you ask a question in Streamlit, it makes a "Phone Call" over HTTP to the Server.
- The Server answers the phone, runs the tool, and sends the answer back over the wire.

**FastAPI** is the software we used to build this "phone system." It's very fast and very modern.

---

## 3. Where is the LangGraph? (The "Brain")

If the tools are the "hands" and the server is the "phone," **LangGraph** is the **BRAIN**.

### 📍 Where to find it?
Open the file: **`langgraph_supervisor_real.py`**

### 🧠 How to study it?
Think of this file like a **Map** or a **Flowchart**. Here is the order of how it works:

1. **The State (`AgentState`)**: At the very top, we define what the brain can remember (the question, the answer, the SQL code, etc.).
2. **The Nodes (The Steps)**: Look for functions like:
   - `guardrail_check`: The "Security Guard." It checks if the question is safe.
   - `supervisor`: The "Manager." It decides: *"Should this go to SQL or RAG?"*
   - `sql_agent` & `biomedical_agent`: The "Workers." They call the tools to get the data.
3. **The Edges (The Arrows)**: At the bottom of the file (look for `graph.add_edge`), we draw the arrows between the steps.
   - Example: *"If the Guardrail says VALID, go to the Supervisor."*

---

## 🕒 Summary for a Beginner

- **FastMCP**: Makes it easy to turn Python code into "Tools" for AI.
- **FastAPI / HTTP**: Let's the UI and the AI talk to each other over a local network.
- **LangGraph**: The master controller that decides which tool to use and when.
- **Pydantic**: Just a "Data Inspector" that makes sure the information being sent isn't broken or weird.

**Next Step for You:** 
Open `langgraph_supervisor_real.py` and just read the names of the functions. You will see how the "Brain" is organized! 🚀
