import os
import pytest
from models import db
from models.sale import Sale, SaleItem
from models.medicine import Company
from models.supplier import Supplier


def test_old_data_migration_and_backfill_invariance(app):
    """Claim 13: Backfill invariants hold for legacy companies -> suppliers and single-item sales -> sale_items."""
    # Verify suppliers were backfilled from companies
    companies = Company.query.all()
    for c in companies:
        supp = Supplier.query.filter_by(name=c.name).first()
        assert supp is not None, f"Company {c.name} was not backfilled to Supplier"

    # Verify sales with legacy medicine_id have corresponding sale_item rows
    legacy_sales = Sale.query.filter(Sale.medicine_id.isnot(None)).all()
    for s in legacy_sales:
        items = SaleItem.query.filter_by(sale_id=s.sale_id).all()
        assert len(items) >= 1
        total_subtotal = sum(float(item.subtotal) for item in items)
        assert abs(total_subtotal - float(s.total or 0.0)) < 0.01


def test_migration_revisions_consistency(app):
    """Verify that Alembic configuration and revision history are resolvable without branch forks or broken heads."""
    from alembic.script import ScriptDirectory

    migrations_dir = os.path.join(app.root_path, "migrations")
    script = ScriptDirectory(migrations_dir)

    # Heads must resolve cleanly to a single head
    heads = script.get_heads()
    assert len(heads) == 1, f"Expected 1 alembic head revision, found {heads}"

    # Verify all revisions can be walked without KeyError or cyclic dependencies
    base = script.get_base()
    assert base is not None
    revisions = list(script.walk_revisions())
    assert len(revisions) >= 2

