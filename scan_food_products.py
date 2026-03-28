import os
import re

file_path = r'c:\Users\raagh\OneDrive\Desktop\krishi (4)\agro\templates\farmer\food_products_purchase.html'

try:
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Pattern: {% ... \n ... %}
    # Matches any block tag split across lines
    pattern = r'\{%\s*[^%]+[\r\n]+\s*[^%]*%\}'
    
    matches = re.findall(pattern, content)
    
    if matches:
        print(f"Found {len(matches)} split block tags.")
        for i, match in enumerate(matches):
            print(f"Match {i+1}: {repr(match)}")
            
        # Fix them
        def replace_func(match):
            inner_content = match.group(0)
            # Remove newlines and join
            return re.sub(r'\s+', ' ', inner_content)
            
        new_content = re.sub(pattern, replace_func, content)
        
        # Also check for split variable tags {{ ... \n ... }}
        pattern_var = r'\{\{\s*[^}]+[\r\n]+\s*[^}]*\}\}'
        matches_var = re.findall(pattern_var, new_content)
        
        if matches_var:
             print(f"Found {len(matches_var)} split variable tags.")
             new_content = re.sub(pattern_var, lambda m: re.sub(r'\s+', ' ', m.group(0)), new_content)
        
        if new_content != content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print("Successfully fixed all split tags.")
        else:
            print("No changes made despite matches (this implies regex replace logic might need adjustment but usually signals no effective change).")

    else:
        # Check variable tags explicitly if no block tags found
        pattern_var = r'\{\{\s*[^}]+[\r\n]+\s*[^}]*\}\}'
        matches_var = re.findall(pattern_var, content)
        if matches_var:
            print(f"Found {len(matches_var)} split variable tags.")
            new_content = re.sub(pattern_var, lambda m: re.sub(r'\s+', ' ', m.group(0)), content)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print("Successfully fixed split variable tags.")
        else:
            print("No split tags found.")

except Exception as e:
    print(f"An error occurred: {e}")
