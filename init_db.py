import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

# USERS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT,
    role TEXT,
    flat_no TEXT
)
""")

# FLATS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS flats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    flat_no TEXT UNIQUE,
    floor_no INTEGER,
    owner_name TEXT,
    phone TEXT
)
""")

# PAYMENTS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    flat_no TEXT,
    month INTEGER,
    year INTEGER,
    amount REAL DEFAULT 1170,
    status TEXT DEFAULT 'Pending',
    payment_date TEXT
)
""")

# EXPENSES TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expense_name TEXT,
    amount REAL,
    expense_date TEXT,
    remarks TEXT
)
""")

# NOTICES TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS notices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    description TEXT,
    notice_type TEXT,
    created_date TEXT,
    is_pinned INTEGER DEFAULT 0
)
""")

# SAVE TABLES
conn.commit()

# =====================================
# AUTO GENERATE 108 FLATS
# =====================================

for floor in range(1, 10):

    for flat in range(1, 13):

        flat_no = f"{floor}{flat:02d}"

        cursor.execute("""
        INSERT OR IGNORE INTO flats
        (flat_no, floor_no)
        VALUES (?, ?)
        """, (flat_no, floor))

conn.commit()
# =====================================
# CREATE RESIDENT ACCOUNTS
# =====================================

for floor in range(1, 10):
    for flat in range(1, 13):

        flat_no = f"{floor}{flat:02d}"

        cursor.execute("""
        INSERT OR IGNORE INTO users
        (username,password,role,flat_no)
        VALUES (?,?,?,?)
        """, (
            flat_no,
            f"{flat_no}@c1",
            "resident",
            flat_no
        ))
# =====================================
# DEFAULT ADMIN
# =====================================

cursor.execute("""
INSERT OR IGNORE INTO users
(username,password,role)
VALUES
('admin','admin123','admin')
""")

conn.commit()
conn.close()

print("Database Created Successfully!")