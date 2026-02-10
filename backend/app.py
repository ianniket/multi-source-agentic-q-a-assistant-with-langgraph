# backend/app.py
import streamlit as st
from langchain_community.utilities import SQLDatabase
from langchain_experimental.sql import SQLDatabaseChain
from langchain_groq import ChatGroq
import os
from dotenv import load_dotenv

load_dotenv()

from backend.lov_extractor import collect_lovs

@st.cache_resource
def get_db():
    return SQLDatabase.from_uri(
        f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )

@st.cache_resource
def setup_chain():
    db = get_db()

    llm = ChatGroq(
        model="llama-3.1-8b-instant",
        groq_api_key=os.getenv("GROQ_API_KEY"),
        temperature=0,
        timeout=30,
        max_retries=2
    )

    schema_info = db.get_table_info()
    lovs = collect_lovs()
    lov_text = "\n".join([f"{k}: {v}" for k, v in lovs.items()])

    system_prompt = f"""
You are an expert PostgreSQL assistant for the Northwind database.

Database schema:
{schema_info}

Sample values (LOVs):
{lov_text}

CRITICAL RULES:
1. Generate ONLY the SQL query - NO explanations, NO markdown, NO code blocks
2. Do NOT use ```sql or ``` or any markdown formatting
3. Start directly with SELECT (not "SQLQuery:" or "Question:" or any prefix)
4. Use exact table and column names from the schema above
5. Do NOT create or reference non-existent tables or columns

CORRECT FORMAT:
SELECT column FROM table WHERE condition;

INCORRECT FORMATS (DO NOT USE):
```sql
SELECT column FROM table;
```

SQLQuery: SELECT column FROM table;

To answer this question, we need to...
SELECT column FROM table;

Query Rules:
- Use proper JOIN syntax when combining tables
- Use appropriate aggregate functions (SUM, COUNT, AVG, etc.) for calculations
- Include GROUP BY when using aggregate functions with other columns
- Use ORDER BY and LIMIT for top/bottom queries
- Handle NULL values appropriately with IS NULL or IS NOT NULL
- Use DISTINCT to remove duplicates when needed
- Format dates properly for PostgreSQL
- Use WHERE clauses to filter results

Remember: Return ONLY the SQL query, nothing else!
"""

    # IMPORTANT: enable intermediate steps
    chain = SQLDatabaseChain.from_llm(
        llm,
        db,
        verbose=True,
        return_intermediate_steps=True
    )

    return chain, system_prompt



# SQL SAFETY
 

def validate_sql(sql: str):
    sql_lower = sql.lower()
    forbidden = ["drop", "delete", "update", "insert", "alter", "truncate"]

    for word in forbidden:
        if word in sql_lower:
            raise ValueError("Unsafe SQL detected!")

    if not sql_lower.strip().startswith("select"):
        raise ValueError("Only SELECT queries are allowed.")


def clean_sql(sql: str) -> str:
    """
    Aggressively clean SQL from LLM output.
    Removes code blocks, prefixes, and explanations.
    """
    # Remove markdown code blocks
    sql = sql.replace("```sql", "").replace("```", "")
    
    # Remove common prefixes
    prefixes_to_remove = [
        "SQLQuery:",
        "Question:",
        "Answer:",
        "SQL:",
        "Query:",
        "To answer this question",
        "To answer the question",
        "We need to",
        "First,",
    ]
    
    for prefix in prefixes_to_remove:
        if prefix in sql:
            # Find the SELECT statement after the prefix
            select_pos = sql.lower().find("select")
            if select_pos != -1:
                sql = sql[select_pos:]
                break
    
    # Remove any text before SELECT
    sql_lower = sql.lower()
    select_pos = sql_lower.find("select")
    if select_pos > 0:
        sql = sql[select_pos:]
    
    # Remove any text after the semicolon (if there's explanation after)
    if ";" in sql:
        sql = sql.split(";")[0] + ";"
    
    return sql.strip()


# LLM CALL WITH RELIABLE SQL EXTRACTION


def ask_with_retry(chain, prompt, retries=2):
    last_error = None

    for attempt in range(retries + 1):
        try:
            response = chain.invoke(prompt)

            result_text = response.get("result", "")
            steps = response.get("intermediate_steps", [])

            sql_query = None
            rows = None
            for step in steps:
                if isinstance(step, dict):
                    sql_query = step.get("sql_cmd") or step.get("query")
                    rows = step.get("result")
                    if sql_query:
                        break

            if not sql_query:
                last_error = "No SQL query was generated"
                continue

            # IMPORTANT: Clean SQL BEFORE validation (remove code blocks)
            sql_query = clean_sql(sql_query)
            
            # Validate SQL safety
            try:
                validate_sql(sql_query)
            except ValueError as ve:
                last_error = f"SQL validation failed: {str(ve)}"
                if attempt < retries:
                    prompt += f"\nError: {last_error}. Please generate a valid SELECT query only WITHOUT code blocks, prefixes, or explanations. Just the SQL query."
                    continue
                else:
                    # On final attempt, return error message
                    return (
                        f"I apologize, but I couldn't generate a safe SQL query for your question. Please try rephrasing your question.",
                        None,
                        None
                    )

            return (result_text, sql_query, rows)

        except Exception as e:
            last_error = str(e)
            if attempt < retries:
                prompt += f"\nFix this error:\n{last_error}\nSQLQuery:"
                continue

    return (
        f"I apologize, but I couldn't generate a safe SQL query for your question. Please try rephrasing your question.",
        None,
        None
    )
