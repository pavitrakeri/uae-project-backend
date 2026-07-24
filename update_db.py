import sqlite3

def update_db():
    conn = sqlite3.connect('visa_validator.db')
    cursor = conn.cursor()
    try:
        cursor.execute("ALTER TABLE image_jobs ADD COLUMN corrected_file_path VARCHAR")
        print("Added corrected_file_path column.")
    except sqlite3.OperationalError:
        print("Column corrected_file_path already exists.")
        
    try:
        cursor.execute("ALTER TABLE image_jobs ADD COLUMN auto_corrected BOOLEAN DEFAULT 0 NOT NULL")
        print("Added auto_corrected column.")
    except sqlite3.OperationalError:
        print("Column auto_corrected already exists.")

    try:
        cursor.execute("ALTER TABLE image_jobs ADD COLUMN can_be_corrected BOOLEAN DEFAULT 0 NOT NULL")
        print("Added can_be_corrected column.")
    except sqlite3.OperationalError:
        print("Column can_be_corrected already exists.")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    update_db()
