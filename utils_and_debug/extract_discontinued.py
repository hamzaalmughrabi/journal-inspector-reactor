import pandas as pd
import os

file_path = "ext_list_Jan_2026.xlsx"
output_file = "discontinued_journals.csv"

def extract_discontinued():
    print(f"Reading {file_path}...")
    try:
        # Read the first sheet
        df = pd.read_excel(file_path, sheet_name=0)
        
        print(f"Total rows found: {len(df)}")
        print(f"Columns: {df.columns.tolist()}")
        
        # Look for the status column - based on common Scopus list formats
        # It's often 'Source Status' or 'Status'
        # Let's search for columns that contain 'Status'
        status_cols = [c for c in df.columns if 'status' in str(c).lower()]
        print(f"Potential status columns: {status_cols}")
        
        if not status_cols:
            print("❌ No status column found. Searching for 'Discontinued' in all columns...")
            mask = df.apply(lambda x: x.astype(str).str.contains('Discontinued', case=False)).any(axis=1)
        else:
            # Check the first status column
            status_col = status_cols[0]
            mask = df[status_col].astype(str).str.contains('Discontinued', case=False)
        
        discontinued_df = df[mask]
        print(f"Found {len(discontinued_df)} discontinued journals.")
        
        # Select relevant columns
        # Scopus lists often have 'Print-ISSN', 'E-ISSN', 'SOURCETITLE'
        rel_cols = [c for c in df.columns if any(x in str(c).lower() for x in ['issn', 'title', 'name', 'status', 'publisher'])]
        print(f"Selected columns for output: {rel_cols}")
        
        final_df = discontinued_df[rel_cols]
        final_df.to_csv(output_file, index=False)
        print(f"Saved to {output_file}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    extract_discontinued()
