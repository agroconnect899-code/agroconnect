import os
import re

file_path = r'c:\Users\raagh\OneDrive\Desktop\krishi (4)\agro\templates\farmer\equipment_detail.html'

if not os.path.exists(file_path):
    print(f"Error: {file_path} not found")
    exit(1)

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Use regex to find the split tag regardless of exact space count
# Target: {{ equipment.seller.location|default:"Location not
#                                         specified" }}
pattern = re.compile(r'\{\{\s*equipment\.seller\.location\|default:\"Location not\s+specified\"\s*\}\}', re.MULTILINE)

if pattern.search(content):
    new_content = pattern.sub('{{ equipment.seller.location|default:"Location not specified" }}', content)
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
        f.flush()
        os.fsync(f.fileno())
    print("Fix applied successfully using regex.")
else:
    # Try literal check just in case
    target = '{{ equipment.seller.location|default:"Location not\n                                        specified" }}'
    if target in content:
        new_content = content.replace(target, '{{ equipment.seller.location|default:"Location not specified" }}')
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
            f.flush()
            os.fsync(f.fileno())
        print("Fix applied successfully using literal match.")
    else:
        print("Could not find the target string.")
