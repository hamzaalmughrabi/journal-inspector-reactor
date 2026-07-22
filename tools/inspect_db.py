import sqlite3
import json

def inspect():
    conn = sqlite3.connect('scopus_cache.db')
    cursor = conn.cursor()
    # Let's try to find journals that have fragmented data or are Book Series
    # Since aggregation_type isn't a column, we'll have to check yearly_data for gaps or just list all
    cursor.execute("SELECT issn, display_name, source_status, yearly_data FROM journal_cache")
    rows = cursor.fetchall()
    for issn, display_name, source_status, yearly_data_json in rows:
        yearly = json.loads(yearly_data_json) if yearly_data_json else []
        years = sorted([y.get('year') for y in yearly], reverse=True)
        
        # Look for gaps or specific user-reported patterns
        if len(years) < 5 or (len(years) > 1 and years[0] - years[-1] > len(years)):
            print(f"ISSN: {issn}")
            print(f"Title: {display_name}")
            print(f"Status: {source_status}")
            print(f"Years: {years}")
            print("-" * 20)
            
    conn.close()

if __name__ == '__main__':
    inspect()
