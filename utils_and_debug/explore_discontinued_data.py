import pandas as pd
import re

file_path = "ext_list_Jan_2026.xlsx"

def explore_discontinued_col():
    print(f"Exploring discontinuation data in: {file_path}")
    df = pd.read_excel(file_path, sheet_name=0)
    
    col_name = df.columns[6]
    print(f"Target Column (Index 6): '{col_name}'")
    
    # Get non-null values
    non_null = df[df[col_name].notnull()][['Source Title', 'ISSN', col_name, 'Coverage', 'Active or Inactive']]
    print(f"Rows with data in this column: {len(non_null)}")
    
    if len(non_null) > 0:
        print("\nSample Data:")
        print(non_null.head(20))
        
        print("\nUnique Values in Column 6:")
        print(non_null[col_name].unique())

if __name__ == "__main__":
    explore_discontinued_col()
