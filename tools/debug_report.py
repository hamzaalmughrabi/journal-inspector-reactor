import pandas as pd
import json
import os

path = "analysis_report_all.csv"
try:
    df = pd.read_csv(path, on_bad_lines='skip', engine='python')
    print(f"Total rows in DataFrame: {len(df)}")
    print(f"Columns: {df.columns.tolist()}")
    
    # Simulate app.py logic
    df.columns = df.columns.astype(str).str.strip()
    if 'AI Reasoning' in df.columns:
        df = df.rename(columns={'AI Reasoning': 'AI Agent Note'})
    
    records = df.to_dict(orient='records')
    print(f"Total records converted: {len(records)}")
    if records:
        print("First record snippet:")
        print(json.dumps(records[0], indent=2)[:500])
except Exception as e:
    print(f"Error: {e}")
