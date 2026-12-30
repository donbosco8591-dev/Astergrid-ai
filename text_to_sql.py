
import pandas as pd
import sqlite3
import ollama

# Sample dataset
data = {
    "City": ["Mumbai", "Pune", "Delhi"],
    "Sales": [50000, 30000, 20000]
}

df = pd.DataFrame(data)

# Create temporary database
conn = sqlite3.connect(":memory:")

df.to_sql("dataset", conn, index=False)

# Enable read-only mode
conn.execute("PRAGMA query_only = ON")

# Allow only SELECT queries on our dataset
def authorize(action, arg1, arg2, db, source):
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK

    if action == sqlite3.SQLITE_READ and arg1 == "dataset":
        return sqlite3.SQLITE_OK

    if action == sqlite3.SQLITE_FUNCTION:
        allowed = {"sum", "avg", "count", "min", "max", "round"}
        if (arg2 or "").lower() in allowed:
            return sqlite3.SQLITE_OK

    return sqlite3.SQLITE_DENY

conn.set_authorizer(authorize)

# User question
question = input("Ask a question about your data: ")

# Instructions for AI
prompt = f"""
Convert the question into a SQLite SELECT query.

Table name: dataset

Columns:
City (TEXT)
Sales (INTEGER)

Question: {question}

Return only one SQL SELECT query.
Do not include explanations or markdown.
Use only the available table and columns.
"""

try:
    # Generate SQL using AI
    response = ollama.chat(
        model="qwen2.5:3b",
        messages=[
            {"role": "user", "content": prompt}
        ],
        options={"temperature": 0}
    )

    query = response["message"]["content"].strip()

    query = query.replace("```sql", "")
    query = query.replace("```", "").strip()

    print("\nGenerated SQL Query:")
    print(query)

    # Execute read-only SQL query
    if query.upper().startswith("SELECT"):

        result = pd.read_sql_query(query, conn)

        print("\nAI Calculation Result:")
        print(result)

    else:
        print("Only SELECT queries are allowed.")

except Exception as e:
    print("Error:", e)

finally:
    conn.close()
