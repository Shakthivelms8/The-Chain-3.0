# view_db.py

import sqlite3
from tabulate import tabulate

# Path to your SQLite database
DB_PATH = "db.sqlite3"

def fetch_table(cursor, table_name):
    """Fetch all data from a table and return headers + rows"""
    cursor.execute(f"PRAGMA table_info({table_name})")
    headers = [col[1] for col in cursor.fetchall()]  # column names
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    return headers, rows

def main():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # List your tables
    tables = [
        "accounts_customuser",
        "accounts_googleuser",
        "accounts_userprofile"
    ]

    for table in tables:
        print(f"\n=== {table} ===")
        headers, rows = fetch_table(cursor, table)
        if rows:
            print(tabulate(rows, headers=headers, tablefmt="grid"))
        else:
            print("No data found.")

    conn.close()

if __name__ == "__main__":
    main()
