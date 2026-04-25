import sqlite3

def init_db():
    conn = sqlite3.connect('school_data.db')
    cursor = conn.cursor()
    
    # 1. School Branding Table (White-label)
    cursor.execute('''CREATE TABLE IF NOT EXISTS school_settings (
                        id INTEGER PRIMARY KEY,
                        school_name TEXT,
                        address TEXT,
                        logo_path TEXT)''')

    # 2. Student Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS students (
                        student_id TEXT PRIMARY KEY,
                        name TEXT,
                        class TEXT,
                        section TEXT,
                        contact TEXT)''')

    # 3. Fees Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS fee_records (
                        receipt_no INTEGER PRIMARY KEY AUTOINCREMENT,
                        student_id TEXT,
                        amount_paid REAL,
                        date TEXT,
                        month TEXT,
                        payment_mode TEXT)''')
    
    # Default school settings if empty
    cursor.execute("SELECT COUNT(*) FROM school_settings")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO school_settings VALUES (1, 'Global International School', '123 Education Lane', 'assets/logo.png')")
        
    conn.commit()
    conn.close()

init_db()