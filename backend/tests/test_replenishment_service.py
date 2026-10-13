import pytest
from datetime import date, timedelta
from models import db
from models.medicine import Medicine, Company
from models.supplier import Supplier
from models.batch import MedicineBatch
from models.purchase import Purchase
from services.replenishment_service import ReplenishmentService


def test_replenishment_create_purchase_orders(app):
    comp = Company(name="Replenish Pharma")
    db.session.add(comp)
    db.session.commit()

    now = date.today()
    med = Medicine(
        name="Low Stock Medicine",
        company_id=comp.company_id,
        batch_no="LOW-01",
        mfg_date=now - timedelta(days=60),
        exp_date=now + timedelta(days=365),
        quantity=5,
        price=20.0
    )
    supp = Supplier(name="Primary Wholesale", contact="9123456789")
    db.session.add_all([med, supp])
    db.session.commit()

    batch = MedicineBatch(
        medicine_id=med.medicine_id,
        batch_no="LOW-01",
        quantity=5,
        status="ACTIVE",
        exp_date=now + timedelta(days=365)
    )
    db.session.add(batch)
    db.session.commit()

    # Create purchase order via replenishment service
    orders = ReplenishmentService.create_purchase_orders([{
        "medicine_id": med.medicine_id,
        "quantity": 100,
        "supplier_id": supp.supplier_id,
        "cost_price": 10.0
    }])

    assert len(orders) == 1
    created_po = orders[0]
    assert created_po.quantity == 100
    assert created_po.status == "Pending"
    assert created_po.supplier_id == supp.supplier_id
