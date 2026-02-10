# 📂 Why This Project is Organized This Way

If you are looking at the `multi_source_agent` folder and wondering why there are so many folders and what they do, this guide is for you. We will start from the very basics.

---

##  PowerShell Scripts (.ps1)

### ❓ What does `.ps1` mean?
The extension `.ps1` stands for **PowerShell Script**.
- **PowerShell** is the modern command-line tool used by Windows.
- A `.ps1` file is like a "to-do list" for your computer. Instead of you typing 10 different commands manually, you just run this one file, and it does everything for you.

### ❓ Why did we make `start_with_mcp.ps1`?
In this project, we have **two separate programs** that need to run at the same time:
1. The **MCP Server** (The "Tool Box" that holds the SQL and PDF tools).
2. The **Streamlit UI** (The "Chat Window" you see in your browser).

Running them manually in two different terminals is annoying and easy to forget. The `.ps1` script:
- Automatically activates your `venv` (virtual environment).
- Opens a new window for the Server.
- Starts the UI in the current window.
- **It ensures the Server starts BEFORE the UI**, so you don't get connection errors.

---

## 🏗️ Folder Breakdown: Why do they exist?

A professional AI project is like a **restaurant**. You don't cook, serve, and take money all at the same table. You divide the work into "stations."

### 1. `ui/` (The Dining Room)
- **Files:** `app.py`
- **Why?** This is the "Front-end." It only handles how things look to the user. It doesn't know how to query a database or read a PDF; it just sends the user's question to the "Kitchen" (The Supervisor).

### 2. `langgraph_supervisor_real.py` (The Head Chef/Supervisor)
- **Why?** This is the brain. It sits in the middle. When a question comes from the UI, the Supervisor decides:
  - Is this off-topic? (Guardrails)
  - Should I send this to the SQL Agent or the RAG Agent? (Routing)
  - How do I remember what we talked about last time? (Memory)

### 3. `mcp_server/` (The Waiter/Service Layer)
- **Why?** We use the **Model Context Protocol (MCP)**. This folder turns our Python code into a standard "API" or "Service."
- **`http_server.py`**: Makes the tools available over the network.
- **`tools/`**: Contains the actual tools (`sql_tool.py`, `rag_tool.py`).
- **Benefit:** It makes the tools portable. You could technically use these same tools in a different project just by connecting to the same server.

### 4. `backend/` (The Kitchen/Internal Logic)
- **Why?** This is where the heavy lifting happens. Each file here is a specialist:
  - **`app.py`**: A specialist in generating SQL code.
  - **`biomedical_adapter.py`**: A specialist in searching through PDF documents.
  - **`db_connect.py`**: A specialist in connecting to the PostgreSQL database.
- **Connection:** The `mcp_server` calls these backend files to get the data.

### 5. `chroma_db/` (The Book Shelf)
- **Why?** This is your **Vector Database**. 
- It stores the "meaning" of your 11 PDF documents as numbers (embeddings). When you ask a medical question, the system looks here to find the most relevant paragraph.

### 6. `shared/` (The Common Pantry)
- **Why?** In larger projects, you often have things that **both** the Server and the UI need to use. 
- Example: If you have a specific list of "Categories" or a "User Mode" setting that both the UI and the Backend need to know about, you put it in `shared` so you don't have to write the same code twice.
- **Note:** It might be empty now, but it is a "best practice" placeholder for shared constants or common utility functions.

### 7. `.env` (The Safe/Vault)
- **Why?** This file stores your "Secrets" (API Keys, Database Passwords). 
- **Connection:** Every part of the project (`backend`, `mcp_server`, `supervisor`) reads from this file to get permission to use Groq or the Database.

---

## 🔗 How are they connected? (The Data Flow)

Follow the journey of a question:

1. **User** types "Top customers" in **`ui/app.py`**.
2. **UI** sends it to **`langgraph_supervisor_real.py`**.
3. **Supervisor** says "This is a business question, go to SQL!"
4. **Supervisor** calls **`mcp_server/http_client.py`**.
5. **Client** sends an HTTP request to **`mcp_server/http_server.py`**.
6. **Server** calls **`mcp_server/tools/sql_tool.py`**.
7. **Tool** calls **`backend/app.py`**.
8. **Backend** uses **`db_connect.py`** to query the **Northwind Database**.
9. **The result travels all the way back up** to show on your screen.

---

## 💡 Summary of Folder Logic

| Folder | What's in it? | Role |
| :--- | :--- | :--- |
| **`ui/`** | Visuals | Interaction |
| **`mcp_server/`** | Network API | Service |
| **`backend/`** | Logic/Code | Engine |
| **`chroma_db/`** | PDF Data | Memory |
| **`shared/`** | Common Code | Utilities |
| **`venv/`** | Python Packages | The Environment |

---

## 🛠️ The Technical "Plumbing" (Advanced)

### 1. `start_with_mcp.ps1`: The Orchestrator
**Is it connected to any code?**
No. This file is **external**. It is the "Master Switch." It doesn't live inside the Python code; instead, it tells Windows to open two separate terminals.
- **Terminal 1:** Runs `python mcp_server/http_server.py`.
- **Terminal 2:** Runs `streamlit run ui/app.py`.
It acts as the **Glue** that holds the two processes together.

### 2. Why FastAPI & Pydantic?
We used these to build a professional-grade server:
- **FastAPI:** Converts your Python tools into a "Web Service." Every tool now has a URL (like `http://localhost:8000/tools/sql`). This makes your system extremely fast and ready for the cloud.
- **Pydantic:** This is the **Data Validator**. It ensures that if we expect a "Question" (String), we don't accidentally receive a "Price" (Number). It protects the server from crashing due to bad data.

### 3. Server (`http_server.py`) vs. Client (`http_client.py`)
This is the **"Dispatcher"** pattern:
- **The Server:** Lives at port 8000. It is a "Passive" listener. It just sits there with the SQL and RAG tools, waiting for someone to call.
- **The Client:** Is used by the **LangGraph Supervisor**. When the Supervisor decides to query the database, it doesn't do it itself. It tells the **Client**: *"Hey, go to port 8000, ask the Server for this SQL query, and bring me back the result."*
- **Why?** This separation means you could move your SQL database to a completely different computer in the future, and you would ONLY have to change the URL in the Client.

### 4. Where is MCP "Connected"?
MCP (Model Context Protocol) is the **Standard** we follow. 
- In `http_server.py`, we use the `FastMCP` library. 
- It "Connects" by wrapping your backend functions (`query_northwind`) and exposing them as **MCP Tools**. 
- Even though we use "HTTP" to talk, the *logic* of the tool definition and metadata follows the MCP standard.

### 5. Managing Paths (How files find each other)
You will notice this block at the top of many files:
```python
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, PROJECT_ROOT)
```
**Why?**
Python is naturally "blind" to folders outside of where the script is running. 
- If you run `http_server.py`, it can't see the `backend/` folder by default.
- This code tells Python: *"Look exactly 2 levels up from where you are. That is the project root. Now you can 'import' everything from anywhere."*
- This ensures that **no matter where you start the script from**, the paths are always accurate.

### 6. The Startup Sequence
1. **PowerShell Script** starts.
2. It launches **MCP Server** first.
3. It **waits for 3 seconds** (using `Start-Sleep`). This is crucial! If Streamlit starts before the Server is "listening," the first query will fail.
4. It launches **Streamlit**, which then looks for the Server at `localhost:8000`.

---

**Built as a robust, decoupled, and professional AI system.** 🚀
