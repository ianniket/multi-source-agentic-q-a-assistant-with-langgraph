import ast
from backend.db_connect import db


def _validate_table_name(table: str) -> str:
    """
    Ensure the provided table name exists in the connected database.
    This prevents SQL injection via the `table` identifier.
    """
    valid_tables = db.get_usable_table_names()
    if table not in valid_tables:
        raise ValueError(f"Invalid table name: {table}")
    return table

def get_lov_for_column(table, column, limit=5):
    # Validate table name to prevent SQL injection
    table = _validate_table_name(table)
    
    # Use double quotes for column names to handle special characters or reserved words safely
    # Note: Column names should also be validated in a production environment
    query = f'SELECT DISTINCT "{column}" FROM "{table}" WHERE "{column}" IS NOT NULL LIMIT {limit};'
    
    raw_result = db.run(query)   # this is a STRING like "[('USA',), ('Germany',)]"
    
    # Convert string → Python list safely
    parsed = ast.literal_eval(raw_result)
    
    # Extract actual values
    return [row[0] for row in parsed]

def collect_lovs():
    return {
        "customers.country": get_lov_for_column("customers", "country"),
        "customers.city": get_lov_for_column("customers", "city"),
        "products.product_name": get_lov_for_column("products", "product_name"),
        "employees.city": get_lov_for_column("employees", "city"),
    }

# Alias for nl_to_sql_chain.py compatibility
get_lovs = get_lov_for_column

if __name__ == "__main__":
    print(collect_lovs())
