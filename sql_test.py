
import pandas as pd
import sqlite3

# Create sample dataset
data = {
    "City": ["Mumbai", "Pune", "Delhi"],
    "Sales": [50000, 30000, 20000]
}

df = pd.DataFrame(data)

# Create temporary SQL database
conn = sqlite3.connect(":memory:")

# Convert dataset into SQL table
df.to_sql(
    "dataset",
    conn,
    index=False,
    if_exists="replace"
)

# SQL query
query = "SELECT SUM(Sales) AS Total_Sales FROM dataset"

# Execute query
result = pd.read_sql_query(query, conn)

print("SQL Calculation Result:")
print(result)

conn.close()
