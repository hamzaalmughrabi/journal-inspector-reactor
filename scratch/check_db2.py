import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()
conn = psycopg2.connect(os.getenv('DATABASE_URL'))
cur = conn.cursor()
cur.execute("SELECT p.eid, a.scopus_author_id, a.affiliation FROM paper_authors a JOIN research_papers p ON p.id = a.paper_id WHERE a.affiliation IS NOT NULL LIMIT 5")
print(cur.fetchall())
