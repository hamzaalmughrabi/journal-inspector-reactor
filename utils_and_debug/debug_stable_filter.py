import pandas as pd

file_path = "ext_list_Jan_2026.xlsx"

def debug_stable_filter():
    print(f"Loading {file_path} for debug...")
    df = pd.read_excel(file_path, sheet_name=0)
    
    status_col = df.columns[4]
    coverage_col = df.columns[5]
    
    # Print unique status values
    print(f"Unique Statuses: {df[status_col].unique()}")
    
    # Get rows with "Active"
    active_df = df[df[status_col].astype(str).str.contains('Active', case=False)]
    print(f"Total Active rows: {len(active_df)}")
    
    if len(active_df) > 0:
        print("\nSample Active Coverage strings:")
        print(active_df[coverage_col].head(20))
        
        # Check for 'ongoing'
        ongoing_count = active_df[coverage_col].astype(str).str.contains('ongoing', case=False).sum()
        print(f"Rows with 'ongoing' in coverage: {ongoing_count}")

if __name__ == "__main__":
    debug_stable_filter()
