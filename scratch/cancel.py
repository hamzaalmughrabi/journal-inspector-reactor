import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()
db_url = os.environ.get('DATABASE_URL')
if not db_url:
    print("No DATABASE_URL found.")
else:
    conn = psycopg2.connect(db_url)
    cur = conn.cursor()
    cur.execute("UPDATE import_batches SET status='partial' WHERE status='running'")
    conn.commit()
    print('Rows updated:', cur.rowcount)
    cur.close()
    conn.close()
