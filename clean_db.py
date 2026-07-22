import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()
conn = psycopg2.connect(os.getenv('DATABASE_URL'))
cur = conn.cursor()
cur.execute("SELECT id, status FROM import_batches WHERE status = 'running'")
print(cur.fetchall())

# "stop every search now"
cur.execute("UPDATE import_batches SET status = 'failed' WHERE status = 'running'")
conn.commit()

# "clean the database"
tables_to_clear = [
    'award_papers',
    'paper_authors',
    'research_papers',
    'import_batches',
    'award_cycles',
    'award_policies',
]
for table in tables_to_clear:
    cur.execute(f"TRUNCATE TABLE {table} CASCADE")

conn.commit()
print("Database cleaned.")
