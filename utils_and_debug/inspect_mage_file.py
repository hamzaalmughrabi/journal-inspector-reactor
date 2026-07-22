import pandas as pd
import json

file_path = "ext_list_Jan_2026.xlsx"

def inspect_excel():
    print(f"Inspecting: {file_path}")
    try:
        xl = pd.ExcelFile(file_path)
        print(f"Sheet names: {xl.sheet_names}")
        
        for sheet in xl.sheet_names:
            print(f"\n--- Checking sheet: {sheet} ---")
            df = pd.read_excel(file_path, sheet_name=sheet, nrows=5)
            print(df.columns.tolist())
            print(df.head())
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    inspect_excel()
