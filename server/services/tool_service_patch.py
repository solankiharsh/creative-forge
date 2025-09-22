# Add Freepik video generation tool to tool_service.py

import re

# Read the current tool_service.py file
with open('tool_service.py', 'r') as f:
    content = f.read()

# Add the import for Freepik tool
freepik_import = "from tools.generate_video_by_freepik import generate_video_by_freepik\n"

# Find where to insert the import (after the last video tool import)
import_pattern = r'(from tools\.generate_video_by_veo3_fast_jaaz import generate_video_by_veo3_fast_jaaz\n)'
content = re.sub(import_pattern, r'\1' + freepik_import, content)

# Add the tool mapping entry
freepik_tool_mapping = '''    "generate_video_by_freepik": {
        "display_name": "Freepik Video Animate",
        "type": "video",
        "provider": "freepik",
        "tool_function": generate_video_by_freepik,
    },'''

# Find where to insert the tool mapping (before the replicate tools section)
tool_mapping_pattern = r'(\s+# ---------------\n\s+# Replicate Tools\n\s+# ---------------)'
content = re.sub(tool_mapping_pattern, freepik_tool_mapping + '\n\1', content)

# Write back to file
with open('tool_service.py', 'w') as f:
    f.write(content)

print("✅ Added Freepik tool to tool_service.py")
