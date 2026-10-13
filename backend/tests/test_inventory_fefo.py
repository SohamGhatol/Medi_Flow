import pytest
from datetime import date, timedelta, datetime
from models import db
from models.medicine import Medicine, Company
from models.batch import MedicineBatch
from services.inventory_service import InventoryService
from services.report_service import ReportService
from errors import InsufficientStockError


def test_fefo_batch_allocation(app):
    comp = Company(name="FEFO Pharma")
    db.session.add(comp)
    db.session.commit()

    now = date.today()
    med = Medicine(name="FEFO Drug", company_id=comp.company_id, batch_no="F1", mfg_date=now, exp_date=now + timedelta(days=500), quantity=35, price=10.0)
    db.session.add(med)
    db.session.commit()

    # Create 3 batches with different expiry dates:
    # Batch 1 expires in 30 days (10 units) -> Should be depleted first
    # Batch 2 expires in 60 days (15 units) -> Should be depleted next
    # Batch 3 expires in 90 days (10 units) -> Depleted last
    b1 = MedicineBatch(medicine_id=med.medicine_id, batch_no="F-EARLY", exp_date=now + timedelta(days=30), quantity=10, status="ACTIVE")
    b2 = MedicineBatch(medicine_id=med.medicine_id, batch_no="F-MID", exp_date=now + timedelta(days=60), quantity=15, status="ACTIVE")
    b3 = MedicineBatch(medicine_id=med.medicine_id, batch_no="F-LATE", exp_date=now + timedelta(days=90), quantity=10, status="ACTIVE")
    db.session.add_all([b1, b2, b3])
    db.session.commit()

    # Request 15 units: Should take 10 from b1, 5 from b2
    allocs = InventoryService.allocate_stock_fefo(
        medicine_id=med.medicine_id, requested_qty=15, allocation_type='sale', reference_id=101
    )

    assert len(allocs) == 2
    assert allocs[0].batch_id == b1.batch_id and allocs[0].quantity == 10
    assert allocs[1].batch_id == b2.batch_id and allocs[1].quantity == 5
    assert b1.quantity == 0 and b1.status == "DEPLETED"
    assert b2.quantity == 10 and b2.status == "ACTIVE"
    assert b3.quantity == 10 and b3.status == "ACTIVE"
    assert med.quantity == 20


def test_fefo_never_allocates_expired_batches(app):
    comp = Company(name="Expired Check Pharma")
    db.session.add(comp)
    db.session.commit()

    now = date.today()
    med = Medicine(name="Expiry Test Med", company_id=comp.company_id, batch_no="EXP01", mfg_date=now, exp_date=now + timedelta(days=100), quantity=20, price=10.0)
    db.session.add(med)
    db.session.commit()

    # 1 expired batch (10 units, status EXPIRED), 1 active batch (10 units, status ACTIVE)
    b_expired = MedicineBatch(medicine_id=med.medicine_id, batch_no="B-EXPIRED", exp_date=now - timedelta(days=10), quantity=10, status="EXPIRED")
    b_active = MedicineBatch(medicine_id=med.medicine_id, batch_no="B-ACTIVE", exp_date=now + timedelta(days=60), quantity=10, status="ACTIVE")
    db.session.add_all([b_expired, b_active])
    db.session.commit()

    # Request 15 units: only 10 active units exist, so must raise InsufficientStockError
    with pytest.raises(InsufficientStockError):
        InventoryService.allocate_stock_fefo(medicine_id=med.medicine_id, requested_qty=15, allocation_type='sale', reference_id=202)

    # Expired batch quantity must remain untouched
    assert b_expired.quantity == 10


def test_stock_reconciliation_invariant_and_fix(client, app):
    comp = Company(name="Recon Test Pharma", contact="recon@test.com")
    db.session.add(comp)
    db.session.commit()

    now = datetime.utcnow().date()
    # 1. Create medicine with mismatched cached quantity
    med = Medicine(
        name="Invariant Test Drug",
        company_id=comp.company_id,
        batch_no="INV001",
        mfg_date=now - timedelta(days=30),
        exp_date=now + timedelta(days=365),
        quantity=50,  # Cached 50
        price=10.0
    )
    db.session.add(med)
    db.session.commit()

    # Create batch with 30 (mismatch: 50 != 30)
    batch = MedicineBatch(
        medicine_id=med.medicine_id,
        batch_no="INV001",
        mfg_date=now - timedelta(days=30),
        exp_date=now + timedelta(days=365),
        quantity=30,
        status="ACTIVE"
    )
    db.session.add(batch)
    db.session.commit()

    # Check reconciliation detects discrepancy
    recon = InventoryService.get_reconciliation()
    assert recon['status'] == 'DISCREPANCIES_FOUND'
    item = next(d for d in recon['discrepancies'] if d['medicine_id'] == med.medicine_id)
    assert item['aggregate_quantity'] == 50
    assert item['batch_quantity'] == 30
    assert item['difference'] == 20

    # Run repair
    repair = InventoryService.reconcile_and_fix()
    assert repair['fixed_count'] >= 1

    # Verify reconciliation is now clean
    recon_after = InventoryService.get_reconciliation()
    med_after = db.session.get(Medicine, med.medicine_id)
    assert med_after.quantity == 30
    assert not any(d['medicine_id'] == med.medicine_id for d in recon_after['discrepancies'])


def test_inventory_expiry_alerts(app):
    alerts = InventoryService.get_expiry_alerts()
    assert "batches" in alerts or "metrics" in alerts

