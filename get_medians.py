import pandas as pd
df = pd.read_csv('scimagojr 2024.csv', sep=';', encoding='latin1', on_bad_lines='skip')
fields = ['Medicine', 'Computer Science', 'Physics', 'Engineering', 'Social Sciences', 'Mathematics', 'Arts and Humanities']
for f in fields:
    median = df[df['Categories'].str.contains(f, na=False)]['Total Docs. (2024)'].median()
    print(f"{f}: {median}")
