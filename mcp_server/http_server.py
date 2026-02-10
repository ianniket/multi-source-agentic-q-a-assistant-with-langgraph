# mcp_server/http_server.py
"""
HTTP-based MCP Server using FastAPI
This provides a REST API for the MCP tools
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sys
import os
import uvicorn

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import tool functions
from mcp_server.tools.sql_tool import query_northwind
from mcp_server.tools.rag_tool import query_pubmed

# Create FastAPI app
app = FastAPI(
    title="Multi-Source Agent MCP Server",
    description="MCP Server exposing SQL and RAG tools via HTTP",
    version="1.0.0"
)


# Request models
class QuestionRequest(BaseModel):
    question: str


# Response models
class ToolResponse(BaseModel):
    success: bool
    data: dict = None
    error: str = None


@app.get("/")
def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "server": "Multi-Source Agent MCP Server",
        "version": "1.0.0",
        "tools": ["sql", "rag"]
    }


@app.get("/health")
def health():
    """Health check"""
    return {"status": "healthy"}


@app.post("/tools/sql", response_model=ToolResponse)
def sql_tool(request: QuestionRequest):
    """
    SQL Tool - Query Northwind database
    """
    try:
        print(f"🔧 MCP Server: Received SQL request: {request.question}")
        result = query_northwind(request.question)
        print(f"✅ MCP Server: SQL request completed")
        
        return ToolResponse(
            success=True,
            data=result
        )
    except Exception as e:
        print(f"❌ MCP Server: SQL request failed: {str(e)}")
        return ToolResponse(
            success=False,
            error=str(e)
        )


@app.post("/tools/rag", response_model=ToolResponse)
def rag_tool(request: QuestionRequest):
    """
    RAG Tool - Query PubMed documents
    """
    try:
        print(f"🔧 MCP Server: Received RAG request: {request.question}")
        result = query_pubmed(request.question)
        print(f"✅ MCP Server: RAG request completed")
        
        return ToolResponse(
            success=True,
            data=result
        )
    except Exception as e:
        print(f"❌ MCP Server: RAG request failed: {str(e)}")
        return ToolResponse(
            success=False,
            error=str(e)
        )


@app.get("/tools/list")
def list_tools():
    """List available tools"""
    return {
        "tools": [
            {
                "name": "sql",
                "endpoint": "/tools/sql",
                "description": "Query Northwind sales database",
                "method": "POST"
            },
            {
                "name": "rag",
                "endpoint": "/tools/rag",
                "description": "Search PubMed biomedical documents",
                "method": "POST"
            }
        ]
    }


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 Starting MCP HTTP Server")
    print("=" * 60)
    print(f"Server: Multi-Source Agent MCP Server")
    print(f"Protocol: HTTP/REST")
    print(f"Port: 8000")
    print(f"")
    print(f"Tools Available:")
    print(f"  1. POST /tools/sql  - Query Northwind database")
    print(f"  2. POST /tools/rag  - Search PubMed documents")
    print(f"")
    print(f"API Docs: http://localhost:8000/docs")
    print("=" * 60)
    print("Server is running... Press Ctrl+C to stop")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
