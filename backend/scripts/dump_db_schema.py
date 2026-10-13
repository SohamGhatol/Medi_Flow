import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from models import db
from sqlalchemy import inspect

app = create_app()

output_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'docs_generated_schema.txt')

lines = []
with app.app_context():
    insp = inspect(db.engine)
    for t in sorted(insp.get_table_names()):
        lines.append(f"TABLE: {t}")
        cols = insp.get_columns(t)
        for c in cols:
            pk = " PK" if c.get('primary_key') else ""
            nullable = " NULL" if c.get('nullable') else " NOT NULL"
            default = f" DEFAULT {c.get('default')}" if c.get('default') is not None else ""
            lines.append(f"  {c['name']:<25} {str(c['type']):<20}{pk}{nullable}{default}")
        fks = insp.get_foreign_keys(t)
        if fks:
            lines.append("  FOREIGN KEYS:")
            for fk in fks:
                lines.append(f"    {fk['constrained_columns']} -> {fk['referred_table']}.{fk['referred_columns']}")
        lines.append("")

content = "\n".join(lines)
with open(output_path, "w", encoding="utf-8") as f:
    f.write(content)

print(f"Generated schema for {len(insp.get_table_names())} tables in {output_path}")
print(content)
