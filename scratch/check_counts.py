import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()
conn = psycopg2.connect(os.getenv('DATABASE_URL'))
cur = conn.cursor()
cur.execute("SELECT count(*) FROM paper_authors WHERE affiliation IS NOT NULL")
print("NOT NULL count:", cur.fetchone()[0])
cur.execute("SELECT count(*) FROM paper_authors WHERE affiliation IS NULL")
print("NULL count:", cur.fetchone()[0])
cur.execute("SELECT affiliation FROM paper_authors WHERE affiliation IS NOT NULL LIMIT 5")
print("Sample affiliations:", cur.fetchall())
