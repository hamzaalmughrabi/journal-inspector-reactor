import os
import traceback
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv('DATABASE_URL')

def db_execute(query, params=None):
    with psycopg2.connect(DB_URL) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            if query.strip().upper().startswith("SELECT"):
                return cur.fetchall()
            conn.commit()

try:
    p = db_execute("SELECT id, eid FROM research_papers WHERE eid = '2-s2.0-105031486792' LIMIT 1")[0]
    author_id = '60429016900'
    db_author = db_execute("SELECT * FROM paper_authors WHERE paper_id = %s AND scopus_author_id = %s", (p['id'], str(author_id)))
    if db_author:
        print(f"  Found in DB: {db_author[0]}")
    else:
        print(f"  NOT FOUND IN DB! (paper_id={p['id']}, scopus_author_id={author_id})")
        all_authors = db_execute("SELECT * FROM paper_authors WHERE paper_id = %s", (p['id'],))
        for x in all_authors:
            print(f"    Available in DB: {x['scopus_author_id']} (type: {type(x['scopus_author_id'])})")
except Exception as e:
    traceback.print_exc()
