import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app

app = create_app()

output_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'docs_generated_routes.txt')

lines = []
for r in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
    if not r.rule.startswith("/api"):
        continue
    methods = ','.join(sorted(r.methods - {'HEAD', 'OPTIONS'}))
    view_func = app.view_functions.get(r.endpoint)
    # Check decorators / docstrings / attributes
    perm = "public"
    func_name = r.endpoint
    
    # Analyze endpoint module/function
    module_name = getattr(view_func, '__module__', '')
    
    # Staff admin routes
    if "admin" in r.rule:
        perm = "Admin"
    elif "customer" in r.rule or "shop" in r.rule:
        if any(unauth in r.rule for unauth in [
            "/customer/login", "/customer/register", "/customer/forgot-password",
            "/customer/reset-password", "/shop/products", "/shop/categories",
            "/shop/search-suggestions", "/shop/check-availability"
        ]):
            perm = "public"
        else:
            perm = "customer"
    elif any(public_route in r.rule for public_route in ["/api/auth/login", "/api/chat/query", "/api/chat/old/query"]):
        perm = "public"
    elif "suppliers" in r.rule:
        perm = "Admin" if methods in ["POST", "PUT", "DELETE"] else "staff"
    elif "staff" in r.rule or "medicines" in r.rule or "sales" in r.rule or "purchase" in r.rule or "inventory" in r.rule or "reports" in r.rule or "demand" in r.rule:
        perm = "staff"
    elif "chat" in r.rule:
        perm = "public" if "query" in r.rule else "staff"
    
    lines.append(f"{methods:<12} {r.rule:<52} {perm:<10} (endpoint: {r.endpoint})")

content = "\n".join(lines)
with open(output_path, "w", encoding="utf-8") as f:
    f.write(content + "\n")

print(f"Generated {len(lines)} routes with permissions in {output_path}")
print(content[:2000])
