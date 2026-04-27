import sqlite3

# Connect to database
conn = sqlite3.connect('database.db')
cursor = conn.cursor()

print("Creating database tables...")

# Drop existing tables if they exist (for clean recreation)
cursor.execute("DROP TABLE IF EXISTS appointments")
cursor.execute("DROP TABLE IF EXISTS availability")
cursor.execute("DROP TABLE IF EXISTS doctors")
cursor.execute("DROP TABLE IF EXISTS users")

# Create users table
cursor.execute("""
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL
)
""")
print("✓ Created users table")

# Create doctors table (with name column)
cursor.execute("""
CREATE TABLE doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    specialization TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")
print("✓ Created doctors table")

# Create availability table
cursor.execute("""
CREATE TABLE availability (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    time TEXT NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (doctor_id) REFERENCES users(id)
)
""")
print("✓ Created availability table")

# Create appointments table
cursor.execute("""
CREATE TABLE appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    doctor_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    time TEXT NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES users(id),
    FOREIGN KEY (doctor_id) REFERENCES users(id)
)
""")
print("✓ Created appointments table")

# Commit changes
conn.commit()
conn.close()

print("\n" + "="*50)
print("Database created successfully!")
print("="*50)
print("\nTables created:")
print("  1. users")
print("  2. doctors (with user_id, name, specialization)")
print("  3. availability")
print("  4. appointments")
print("\nYou can now start the application with: python app.py")