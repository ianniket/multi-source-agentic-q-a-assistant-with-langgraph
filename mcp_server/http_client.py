# mcp_server/http_client.py
"""
HTTP Client for MCP Server
Communicates with the MCP server via HTTP/REST
"""

import requests
import json
from typing import Dict


class MCPHTTPClient:
    """HTTP client for MCP server"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
        
    def check_health(self) -> bool:
        """Check if server is running"""
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=2)
            return response.status_code == 200
        except:
            return False
    
    def call_sql_tool(self, question: str) -> Dict:
        """
        Call SQL tool on MCP server
        
        Args:
            question: SQL question
            
        Returns:
            Result dictionary
        """
        print(f"📡 MCP Client: Sending SQL request to server...")
        
        try:
            response = self.session.post(
                f"{self.base_url}/tools/sql",
                json={"question": question},
                timeout=180  # Increased to 3 minutes for LLM processing
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("success"):
                print(f"✅ MCP Client: Received response from server")
                return result.get("data", {})
            else:
                error = result.get("error", "Unknown error")
                print(f"❌ MCP Client: Server returned error: {error}")
                raise Exception(f"MCP Server error: {error}")
                
        except requests.exceptions.ConnectionError:
            print(f"❌ MCP Client: Cannot connect to server at {self.base_url}")
            raise Exception(f"MCP Server not running. Start it with: python mcp_server/http_server.py")
        except requests.exceptions.Timeout:
            print(f"❌ MCP Client: Request timeout")
            raise Exception("MCP Server request timeout")
        except Exception as e:
            print(f"❌ MCP Client: Error: {str(e)}")
            raise
    
    def call_rag_tool(self, question: str) -> Dict:
        """
        Call RAG tool on MCP server
        
        Args:
            question: RAG question
            
        Returns:
            Result dictionary
        """
        print(f"📡 MCP Client: Sending RAG request to server...")
        
        try:
            response = self.session.post(
                f"{self.base_url}/tools/rag",
                json={"question": question},
                timeout=180  # Increased to 3 minutes for LLM processing
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("success"):
                print(f"✅ MCP Client: Received response from server")
                return result.get("data", {})
            else:
                error = result.get("error", "Unknown error")
                print(f"❌ MCP Client: Server returned error: {error}")
                raise Exception(f"MCP Server error: {error}")
                
        except requests.exceptions.ConnectionError:
            print(f"❌ MCP Client: Cannot connect to server at {self.base_url}")
            raise Exception(f"MCP Server not running. Start it with: python mcp_server/http_server.py")
        except requests.exceptions.Timeout:
            print(f"❌ MCP Client: Request timeout")
            raise Exception("MCP Server request timeout")
        except Exception as e:
            print(f"❌ MCP Client: Error: {str(e)}")
            raise
    
    def list_tools(self) -> Dict:
        """List available tools"""
        response = self.session.get(f"{self.base_url}/tools/list")
        response.raise_for_status()
        return response.json()


# Singleton instance
_client = None


def get_mcp_client() -> MCPHTTPClient:
    """Get or create MCP HTTP client singleton"""
    global _client
    if _client is None:
        _client = MCPHTTPClient()
    return _client


# Convenience functions
def query_northwind_via_mcp(question: str) -> Dict:
    """Query Northwind via MCP server"""
    client = get_mcp_client()
    return client.call_sql_tool(question)


def query_pubmed_via_mcp(question: str) -> Dict:
    """Query PubMed via MCP server"""
    client = get_mcp_client()
    return client.call_rag_tool(question)
