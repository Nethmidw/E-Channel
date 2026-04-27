# verify_db.py
import sqlite3

conn = sqlite3.connect('database.db')
cursor = conn.cursor()

# Check if table exists
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print("Tables in database:", tables)

# Check availability table structure
cursor.execute("PRAGMA table_info(availability);")
columns = cursor.fetchall()
print("\nAvailability table columns:", columns)

conn.close()
