import pandas as pd

file_path = "ext_list_Jan_2026.xlsx"

def deep_inspect():
    print(f"Deep Inspection: {file_path}")
    xl = pd.ExcelFile(file_path)
    
    for sheet in xl.sheet_names:
        print(f"\n--- Sheet: {sheet} ---")
        df = pd.read_excel(file_path, sheet_name=sheet, nrows=50) # Increased nrows
        print(f"Columns: {df.columns.tolist()}")
        
        # Search for columns that might have 'Discontinued'
        potential_data = df.apply(lambda x: x.astype(str).str.contains('Discontinued', case=False)).any()
        cols_with_term = potential_data[potential_data == True].index.tolist()
        if cols_with_term:
            print(f"Columns containing 'Discontinued' (first 10 rows search): {cols_with_term}")
            
        # Also check for 'Active' or 'Inactive'
        potential_data_active = df.apply(lambda x: x.astype(str).str.contains('Active', case=False)).any()
        cols_with_active = potential_data_active[potential_data_active == True].index.tolist()
        if cols_with_active:
            print(f"Columns containing 'Active' (first 10 rows search): {cols_with_active}")

if __name__ == "__main__":
    deep_inspect()
