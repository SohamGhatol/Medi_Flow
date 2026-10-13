import os
import re

root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

files = []
for root, _, fs in os.walk(root_dir):
    if any(skip in root for skip in ['node_modules', '.git', 'venv', '__pycache__', 'build', 'dist']):
        continue
    for f in fs:
        if f.endswith(('.py', '.js', '.jsx', '.ts', '.tsx')):
            files.append(os.path.join(root, f))

env_vars = {}
for path in files:
    rel_path = os.path.relpath(path, root_dir)
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as fp:
            c = fp.read()
            # Match os.getenv("FOO"), _required("FOO"), os.environ["FOO"], os.environ.get("FOO")
            for m in re.finditer(r'(?:os\.getenv|_required|os\.environ\.get|environ\[)\([\'\"]([A-Z0-9_]+)', c):
                var = m.group(1)
                env_vars.setdefault(var, set()).add(rel_path)
            # Match process.env.FOO or process.env['FOO'] or required('FOO')
            for m in re.finditer(r'(?:process\.env\.([A-Z0-9_]+)|process\.env\[[\'\"]([A-Z0-9_]+)[\'\"]|required\([\'\"]([A-Z0-9_]+))', c):
                var = m.group(1) or m.group(2) or m.group(3)
                if var:
                    env_vars.setdefault(var, set()).add(rel_path)
    except Exception:
        pass

out_path = os.path.join(root_dir, 'docs_generated_env_vars.txt')
lines = []
for var in sorted(env_vars.keys()):
    usages = ", ".join(sorted(env_vars[var]))
    lines.append(f"{var:<30} ({usages})")

content = "\n".join(lines)
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(content + "\n")

print(f"Found {len(env_vars)} env vars:")
print(content)
