import pandas as pd
import os

filename = "ext_list_Jan_2026.xlsx"
if os.path.exists(filename):
    print(f"--- Info for {filename} ---")
    xl = pd.ExcelFile(filename)
    print(f"Sheet Names: {xl.sheet_names}")
    
    for sheet in xl.sheet_names:
        df = pd.read_excel(filename, sheet_name=sheet, nrows=1)
        print(f"Sheet '{sheet}' columns: {list(df.columns)}")
        # We can't easily get the row count without reading the whole thing, 
        # but we can try just enough to see what's in there.
else:
    print(f"File not found: {filename}")
