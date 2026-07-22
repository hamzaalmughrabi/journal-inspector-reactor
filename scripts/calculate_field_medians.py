import pandas as pd
import numpy as np

def calculate_medians(csv_path, target_year='2023'):
    """
    Calculates the baseline median document volumes for academic fields using SJR data.
    Based on SCImago Journal Rank (SJR) data derived from Scopus.
    """
    try:
        # Load the SCImago dataset (comma-separated or semi-colon separated)
        df = pd.read_csv(csv_path, sep=';', engine='python', encoding='latin1', on_bad_lines='skip')
        
        # Mapping for the IRG system target fields
        target_fields = [
            'Medicine', 'Computer Science', 'Physics', 'Engineering', 
            'Social Sciences', 'Mathematics', 'Arts and Humanities'
        ]
        
        print(f"--- Disciplinary Baseline Analysis (Audit Cycle: {target_year}) ---")
        
        for field in target_fields:
            # Filter rows where the category/subject area mentions our target field
            # Handling potential column name variations from different SJR releases
            cat_col = 'Categories' if 'Categories' in df.columns else 'Subject Area'
            count_col = f'Total Docs. ({target_year})'
            
            mask = df[cat_col].str.contains(field, case=False, na=False)
            field_df = df[mask]
            
            if not field_df.empty:
                median = field_df[count_col].median()
                print(f"{field:<20} | Median: {median:>4.0f}")
            else:
                print(f"{field:<20} | No Data found")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    # Target the provided scimagojr 2024.csv file
    calculate_medians('scimagojr 2024.csv', target_year='2024')
