import re

files = ['static/zu_dashboard.html', 'static/author-search.html', 'static/journal-search.html', 'static/dashboard.html']
awards_html = """
            <div class="px-4 pt-4 pb-1">
                <p class="text-[9px] font-black text-on-surface-variant/60 uppercase tracking-widest pl-4">Awards Module</p>
            </div>
            <a class="flex items-center gap-4 py-3 text-on-surface-variant hover:text-primary pl-8 hover:bg-surface-container-high transition-colors font-headline font-bold" href="/awards-dashboard">
                <span class="material-symbols-outlined">workspace_premium</span>
                <span class="text-sm">Research Awards</span>
            </a>"""

for f in files:
    try:
        with open(f, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # Prevent double adding
        if "Awards Module" in content and "Research Awards" in content:
            continue
            
        new_content = re.sub(r'(<span class="text-sm">Research Scanner</span>\s*</a>)', r'\1\n' + awards_html, content)
        with open(f, 'w', encoding='utf-8') as file:
            file.write(new_content)
        print(f"Patched {f}")
    except Exception as e:
        print(f"Failed {f}: {e}")
