import os
import re

folders = ["Journal_Scanner", "Author_Scanner", "Institution_Dashboard"]

remove_terms = [
    r'\s*\(Abstract\)', r'\s*\(OA\)', r'\s*\(APCs\)', r'\s*\(Impact Factor\)',
    r'\s*\(Onboarding Tooltips\)', r'\s*\(Responsive Design\)', r'\s*\(Email Alerts\)',
    r'\s*\(Dark Mode\)', r'\s*\(Network Graphs\)', r'\s*\(Filtering\)', r'\s*\(Network\)',
    r'\s*\(Profile Cards\)', r'\s*\(Above the fold\)', r'\s*\(Collapse/Expand\)',
    r'\s*\(CV Export\)', r'\s*\(CV/Resume\)', r'\s*\(Bird\'s-eye view\)', r'\s*\(KPIs\)',
    r'\s*\(Insights\)', r'\s*\(Custom Dashboards\)', r'\s*\(Background Task\)',
    r'\s*\(Enterprise-grade\)', r'\s*\(Data Grids\)', r'\s*\(Drill-down\)',
    r'\s*\(Customizable Dashboards\)', r'\s*\(Customizable Widgets\)', r'\s*\(Data Overload\)',
    r'\s*\(Collapse\)', r'\s*\(Onboarding\)', r'\s*\(OA Fees\)', r'\s*\(Tooltips\)',
    r'\s*\(Alerts\)', r'\s*\(Mode\)', r'\s*\(Design\)', r'\s*\(Confidential\)'
]

wrap_terms = [
    "Journal Scanner", "Author Scanner", "Institution Dashboard",
    "H-index", "CiteScore", "Impact Factor", "PDF", "Excel", "Widgets", "Enterprise"
]

def process_file(filepath):
    if not os.path.exists(filepath):
        return
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
        
    # Remove unimplemented features from Journal_Scanner
    if "overview.tex" in filepath and "Journal_Scanner" in filepath:
        content = re.sub(r'\\item \\textbf\{التوصيات الذكية:\}.*?\n', '', content)
        content = re.sub(r'\\item \\textbf\{لوحة تحكم المؤسسات:\}.*?\n', '', content)

    # Remove all English translations in parentheses to avoid BiDi text corruption
    for term in remove_terms:
        content = re.sub(term, '', content, flags=re.IGNORECASE)
        
    # Wrap necessary English proper nouns in \textenglish{} so they render LTR correctly
    for term in wrap_terms:
        # Prevent double wrapping
        content = content.replace(f'\\textenglish{{{term}}}', term)
        content = content.replace(term, f'\\textenglish{{{term}}}')

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

for folder in folders:
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".tex") or file.endswith(".sty"):
                process_file(os.path.join(root, file))

print("Fixed English-Arabic bidirectional text issues and removed unimplemented features.")
