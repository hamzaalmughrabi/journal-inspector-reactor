import os
import psycopg2
import time
from dotenv import load_dotenv

load_dotenv()
db_url = os.environ.get('DATABASE_URL')
if db_url:
    conn = psycopg2.connect(db_url)
    conn.autocommit = True
    cur = conn.cursor()
    
    print("Renaming table to force background threads to fail...")
    cur.execute("ALTER TABLE import_batches RENAME TO import_batches_temp;")
    
    print("Waiting for 10 seconds to ensure background threads hit the error and exit...")
    time.sleep(10)
    
    print("Renaming table back...")
    cur.execute("ALTER TABLE import_batches_temp RENAME TO import_batches;")
    
    print("Done. Background threads should be dead.")
    cur.close()
    conn.close()
