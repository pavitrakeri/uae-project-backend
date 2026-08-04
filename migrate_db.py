from app.database import engine
from sqlalchemy import text

def upgrade():
    with engine.begin() as conn:
        try:
            conn.execute(text("ALTER TABLE image_jobs ADD COLUMN webhook_url VARCHAR"))
            print("Added webhook_url")
        except Exception as e:
            print(f"webhook_url already exists or error: {e}")
            
        try:
            conn.execute(text("ALTER TABLE image_jobs ADD COLUMN extracted_data JSON"))
            print("Added extracted_data")
        except Exception as e:
            print(f"extracted_data already exists or error: {e}")

if __name__ == "__main__":
    upgrade()
