import sqlite3
import pandas as pd

conn = sqlite3.connect("data/data_pulse.db")

df = pd.read_sql_query(
    "SELECT * FROM activity_log ORDER BY in_time DESC",
    conn
)

print(df)

conn.close()