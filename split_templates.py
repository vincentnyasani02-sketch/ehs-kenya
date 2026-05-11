import os
import re

fname = 'templates/all_templates.html'
with open(fname, 'r', encoding='utf-8') as f:
    content = f.read()

# Pattern matches the comment block and extracts the filename
pattern = r'<!-- ============================================================\s+([a-zA-Z0-9_]+\.html)\s+============================================================ -->'

parts = re.split(pattern, content)
# parts[0] is everything before the first comment block (might be empty or whitespace)
# then it alternates: filename, content, filename, content...

for i in range(1, len(parts), 2):
    filename = parts[i].strip()
    file_content = parts[i+1].strip() + '\n'
    
    filepath = os.path.join('templates', filename)
    with open(filepath, 'w', encoding='utf-8') as out:
        out.write(file_content)
    print(f"Created {filepath}")
