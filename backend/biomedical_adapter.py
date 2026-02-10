import os
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# Use local ChromaDB folder (relative path)
CHROMA_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "chroma_db")
print(f"🔬 Biomedical Adapter using DB at: {CHROMA_DB_PATH}")

embedding = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

try:
    vectorstore = Chroma(
        persist_directory=CHROMA_DB_PATH,
        embedding_function=embedding
    )
    print(f"✅ ChromaDB loaded successfully")
except Exception as e:
    print(f"❌ Error initializing vectorstore: {e}")
    vectorstore = None

# Use ChatGroq with Llama for better responses
llm = ChatGroq(
    model="llama-3.1-8b-instant",
    groq_api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.3
)

def answer_biomedical_question(question: str) -> dict:
    if not vectorstore:
        return {
            "answer": "Error: Biomedical database (ChromaDB) not found or could not be loaded.",
            "source": "pubmed_rag",
            "chunks": []
        }
        
    # Retrieve relevant documents
    docs = vectorstore.similarity_search(question, k=6)

    if not docs:
        return {
            "answer": "No relevant biomedical literature found in the database for this question.",
            "source": "pubmed_rag",
            "chunks": []
        }

    # Build context from retrieved documents
    context = "\n\n".join([f"Document {i+1}:\n{d.page_content}" for i, d in enumerate(docs)])

    # Improved prompt for better answers
    prompt = f"""You are a medical research assistant. Answer the question based ONLY on the provided biomedical literature.

Context from research papers:
{context}

Question: {question}

Instructions:
- Provide a clear, comprehensive answer
- Use information from the documents above
- If the documents don't contain enough information, say so
- Be specific and cite key findings
- Use medical terminology appropriately

Answer:"""

    # Get response from LLM
    response = llm.invoke(prompt)
    
    # Handle both string and list responses
    if hasattr(response, 'content'):
        if isinstance(response.content, list):
            answer = str(response.content[0]) if response.content else "Unable to generate answer."
        else:
            answer = response.content
    else:
        answer = str(response)

    return {
        "answer": answer,
        "source": "pubmed_rag",
        "chunks": docs
    }
