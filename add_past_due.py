import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

try:
    cursor.execute("""
        ALTER TABLE flats
        ADD COLUMN past_due REAL DEFAULT 0
    """)

    print("past_due column added successfully!")

except Exception as e:
    print(e)

conn.commit()
conn.close()