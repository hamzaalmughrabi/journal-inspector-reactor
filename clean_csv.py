import csv

input_file = r"C:\Users\hamza\Downloads\Scopus-Author.csv"
output_file = r"C:\Users\hamza\Downloads\Scopus-Author-Clean.csv"

with open(input_file, 'r', encoding='utf-8') as infile, \
     open(output_file, 'w', encoding='utf-8', newline='') as outfile:
    
    # Read raw lines to skip the first 5 Scopus lines
    lines = infile.readlines()
    data_lines = lines[5:]
    
    reader = csv.reader(data_lines)
    writer = csv.writer(outfile)
    
    for i, row in enumerate(reader):
        if not row:
            continue
            
        # The header is row 0. We expect 5 columns.
        while len(row) < 5:
            row.append("")
            
        writer.writerow(row)

print("CSV Cleaned!")
