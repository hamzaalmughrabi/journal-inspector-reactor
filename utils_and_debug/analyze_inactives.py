import pandas as pd
import re

file_path = "ext_list_Jan_2026.xlsx"

def analyze_inactive():
    print(f"Analyzing Inactive journals in: {file_path}")
    # Read first 10000 rows to find some inactives (usually scattered)
    df = pd.read_excel(file_path, sheet_name=0)
    
    print(f"Total rows: {len(df)}")
    
    # Check column 4: Active or Inactive
    status_col = df.columns[4]
    coverage_col = df.columns[5]
    print(f"Status Column: {status_col}")
    print(f"Coverage Column: {coverage_col}")
    
    inactive_mask = df[status_col].astype(str).str.contains('Inactive', case=False)
    inactive_df = df[inactive_mask]
    
    print(f"Found {len(inactive_df)} Inactive journals in the whole sheet.")
    
    if len(inactive_df) > 0:
        print("\nSample Inactive Journals:")
        sample = inactive_df[['Source Title', 'ISSN', status_col, coverage_col]].head(20)
        print(sample)
        
        # Test parsing coverage
        print("\nTest Coverage Parsing:")
        for cov in sample[coverage_col]:
            print(f"Raw: {cov}")
            # Regex for years like 2018-2021
            match = re.search(r'(\d{4})-(\d{4})', str(cov))
            if match:
                print(f"  Parsed: Start={match.group(1)}, End={match.group(2)}")
            elif 'ongoing' in str(cov).lower():
                print("  Status: Ongoing")
            else:
                print("  Status: Unknown format")

if __name__ == "__main__":
    analyze_inactive()
