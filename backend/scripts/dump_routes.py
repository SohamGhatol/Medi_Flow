import os
import sys

# Ensure backend directory is in python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app

app = create_app()

output_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'docs_generated_routes.txt')

lines = []
for r in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
    if r.rule.startswith("/api"):
        methods = ','.join(sorted(r.methods - {'HEAD', 'OPTIONS'}))
        lines.append(f"{methods:<12} {r.rule} (endpoint: {r.endpoint})")

content = "\n".join(lines)
with open(output_path, "w", encoding="utf-8") as f:
    f.write(content + "\n")

print(f"Generated {len(lines)} routes in {output_path}")
print(content)
