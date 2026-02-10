import os
from dotenv import load_dotenv
from langchain_community.utilities import SQLDatabase
from sqlalchemy import create_engine

# Load environment variables
load_dotenv(dotenv_path="../.env")

# Get database credentials from environment

db_user = os.getenv("DB_USER", "postgres")
db_password = os.getenv("DB_PASSWORD", "root123")
db_host = os.getenv("DB_HOST", "localhost")
db_port = os.getenv("DB_PORT", "5432")
db_name = os.getenv("DB_NAME", "northwind")

# Build connection string
DB_URI = f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

def get_engine():
    """
    Returns a SQLAlchemy engine for the Northwind database.
    Used by nl_to_sql_chain.py for database operations.
    """
    return create_engine(DB_URI)

def get_db():
    """
    Returns a LangChain SQLDatabase instance.
    """
    return SQLDatabase.from_uri(DB_URI)

# For backwards compatibility and testing
db = get_db()

if __name__ == "__main__":
    print("✅ Connected successfully!")
    print("📊 Tables in database:")
    print(db.get_usable_table_names())
