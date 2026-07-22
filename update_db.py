import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()
conn = psycopg2.connect(os.getenv('DATABASE_URL'))
cur = conn.cursor()
cur.execute("UPDATE award_cycles SET load_date_from = '2026-01-01' WHERE status = 'active';")
conn.commit()
print('Updated active cycles to start from 2026-01-01')
