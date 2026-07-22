import os
import re

folders = ["Journal_Scanner", "Author_Scanner", "Institution_Dashboard"]

for folder in folders:
    main_tex_path = os.path.join(folder, "main.tex")
    style_path = os.path.join(folder, "styles", "report_style.sty")
    
    if not os.path.exists(main_tex_path):
        continue
        
    with open(main_tex_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    product_match = re.search(r'\\textbf\{(.*?)\}', content)
    product_name = product_match.group(1) if product_match else folder.replace('_', ' ')
    
    new_main_tex = f"""\\documentclass[11pt, a4paper]{{article}}
\\usepackage{{styles/report_style}}

\\begin{{document}}

\\begin{{center}}
    {{\\Huge \\textcolor{{primaryColor}}{{\\textbf{{{product_name}}}}}}} \\\\[0.4cm]
    {{\\LARGE \\textcolor{{secondaryColor}}{{التقرير التنفيذي لتقييم المنتج}}}} \\\\[0.4cm]
    {{\\large إعداد: مستشار المنتج وخبير تجربة المستخدم \\quad | \\quad \\today}}
\\end{{center}}
\\vspace{{0.4cm}}

\\input{{sections/executive_summary}}
\\input{{sections/overview}}
\\input{{sections/evaluation}}
\\input{{sections/recommendations}}
\\input{{sections/conclusion}}

\\end{{document}}
"""
    with open(main_tex_path, "w", encoding="utf-8") as f:
        f.write(new_main_tex)
        
    if os.path.exists(style_path):
        with open(style_path, "r", encoding="utf-8") as f:
            style_content = f.read()
        
        # Adjust margins
        style_content = re.sub(r'\\geometry\{.*?\}', r'\\geometry{a4paper, margin=1.5cm, top=2cm, bottom=2cm}', style_content)
        
        # Adjust header sizes
        style_content = style_content.replace(r'\Huge\bfseries', r'\LARGE\bfseries')
        style_content = style_content.replace(r'\Large\bfseries', r'\large\bfseries')
        style_content = style_content.replace(r'{\color{primaryColor}\large\bfseries}', r'{\color{primaryColor}\normalsize\bfseries}')
        
        # Add compact spacing
        if '\\titlespacing' not in style_content:
            style_content += "\n% Compact Spacing\n"
            style_content += "\\titlespacing*{\\section}{0pt}{1.5ex plus 1ex minus .2ex}{1ex plus .2ex}\n"
            style_content += "\\titlespacing*{\\subsection}{0pt}{1.2ex plus 1ex minus .2ex}{0.8ex plus .2ex}\n"
            style_content += "\\titlespacing*{\\subsubsection}{0pt}{1ex plus 1ex minus .2ex}{0.5ex plus .2ex}\n"
        
        # Make the card boxes tighter
        style_content = style_content.replace(r'enlarge top by=2mm', r'enlarge top by=1mm')
        style_content = style_content.replace(r'enlarge bottom by=2mm', r'enlarge bottom by=1mm')
        
        with open(style_path, "w", encoding="utf-8") as f:
            f.write(style_content)

print("Updated reports for strict 2-page limits.")
