import sqlite3

# Connect to database
conn = sqlite3.connect('database.db')
cursor = conn.cursor()

print("=" * 50)
print("CHECKING DATABASE...")
print("=" * 50)

# Check users table
print("\n1. USERS TABLE:")
cursor.execute("SELECT id, name, email, role FROM users")
users = cursor.fetchall()
for user in users:
    print(f"   ID: {user[0]}, Name: {user[1]}, Email: {user[2]}, Role: {user[3]}")

# Check doctors table
print("\n2. DOCTORS TABLE:")
cursor.execute("SELECT * FROM doctors")
doctors = cursor.fetchall()
if doctors:
    for doctor in doctors:
        print(f"   {doctor}")
else:
    print("   NO DOCTORS FOUND!")

# Find doctors in users table but not in doctors table
print("\n3. FINDING MISSING DOCTORS...")
cursor.execute("""
    SELECT u.id, u.name 
    FROM users u 
    LEFT JOIN doctors d ON u.id = d.user_id 
    WHERE u.role = 'doctor' AND d.user_id IS NULL
""")
missing_doctors = cursor.fetchall()

if missing_doctors:
    print(f"   Found {len(missing_doctors)} doctor(s) missing from doctors table:")
    for doc in missing_doctors:
        print(f"   - User ID: {doc[0]}, Name: {doc[1]}")
    
    # Fix: Add missing doctors
    print("\n4. FIXING: Adding missing doctors to doctors table...")
    for doc in missing_doctors:
        cursor.execute(
            "INSERT INTO doctors (user_id, name, specialization) VALUES (?, ?, ?)",
            (doc[0], doc[1], 'General Physician')
        )
        print(f"   ✓ Added {doc[1]} to doctors table")
    
    conn.commit()
    print("\n✅ DATABASE FIXED!")
else:
    print("   All doctors are properly registered.")

# Verify fix
print("\n5. VERIFICATION - DOCTORS TABLE AFTER FIX:")
cursor.execute("SELECT user_id, name, specialization FROM doctors")
doctors = cursor.fetchall()
for doctor in doctors:
    print(f"   User ID: {doctor[0]}, Name: {doctor[1]}, Specialization: {doctor[2]}")

conn.close()
print("\n" + "=" * 50)
print("DONE!")
print("=" * 50)