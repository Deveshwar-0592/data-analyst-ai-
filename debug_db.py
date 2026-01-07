# debug_db.py
import sqlite3
import os
import db

print("--- DATABASE DEBUGGER ---")
print(f"Path in db.py: {db.DB_NAME}")

if os.path.exists(db.DB_NAME):
    print("File found.")
else:
    print("File NOT found.")
    print(os.getcwd())

try:
    print("Testing connection...")
    tables = db.get_all_tables()
    if not tables:
        print("No tables found.")
    else:
        print(f"Found {len(tables)} tables:")
        for t in tables:
            print(f"- {t['name']}")
            c = db.count_rows(t['name'])
            print(f"  rows: {c}")
except Exception as e:
    print(f"Connection failed: {e}")

print("--- END ---")
