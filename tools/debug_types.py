import pandas as pd
import json
import numpy as np

path = "analysis_report_all.csv"
try:
    df = pd.read_csv(path, on_bad_lines='skip', engine='python')
    records = df.to_dict(orient='records')
    first_row = records[0]
    for k, v in first_row.items():
        print(f"Key: {k}, Value: {v}, Type: {type(v)}")
        
    print("\nTesting json.dumps on the first row...")
    try:
        json.dumps(first_row)
        print("Success!")
    except Exception as e:
        print(f"FAILED json.dumps: {e}")

except Exception as e:
    print(f"Error: {e}")
