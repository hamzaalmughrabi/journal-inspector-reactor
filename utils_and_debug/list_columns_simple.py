import pandas as pd

file_path = "ext_list_Jan_2026.xlsx"

def list_all_columns():
    print(f"Reading columns from: {file_path}")
    df = pd.read_excel(file_path, sheet_name=0, nrows=0)
    print("All Columns in first sheet:")
    for i, col in enumerate(df.columns):
        print(f"{i}: {col}")

if __name__ == "__main__":
    list_all_columns()
