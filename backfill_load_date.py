import psycopg2
import os

DATABASE_URL = os.environ.get('DATABASE_URL')
if not DATABASE_URL:
    print("No DATABASE_URL")
    exit(1)

conn = psycopg2.connect(DATABASE_URL)
cur = conn.cursor()
# Update missing load_date with created_at or first_import_at
cur.execute("UPDATE research_papers SET load_date = first_import_at WHERE load_date IS NULL")
print(f"Updated {cur.rowcount} missing load_date rows.")
conn.commit()
conn.close()
