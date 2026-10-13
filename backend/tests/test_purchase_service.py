import pytest
from datetime import date, timedelta
from models import db
from models.medicine import Medicine, Company
from models.supplier import Supplier
from models.purchase import Purchase
from models.batch import MedicineBatch
from services.purchase_service import PurchaseService
from services.supplier_service import SupplierService
from errors import ValidationError, ConflictError


def test_receiving_purchase_updates_stock(app):
    company = Company(name="Procure Pharma")
    db.session.add(company)
    db.session.commit()

    med = Medicine(
        name="Procure Antibiotic", company_id=company.company_id, batch_no="INIT-01",
        mfg_date=date.today(), exp_date=date.today() + timedelta(days=365), quantity=0, price=10.0
    )
    db.session.add(med)
    db.session.commit()

    supp = Supplier(name="Alpha Distributors", contact="9876543210")
    db.session.add(supp)
    db.session.commit()

    purchase_data = {
        "supplier_id": supp.supplier_id,
        "medicine_id": med.medicine_id,
        "quantity": 100,
        "cost_price": 7.5,
        "invoice_no": "INV-P-001",
        "batch_no": "BATCH-NEW-01",
        "mfg_date": date.today().strftime("%Y-%m-%d"),
        "exp_date": (date.today() + timedelta(days=180)).strftime("%Y-%m-%d"),
        "status": "Received"
    }

    purchase = PurchaseService.create_purchase(purchase_data)
    assert purchase.purchase_id is not None
    assert purchase.quantity == 100
    assert med.quantity == 100

    batch = MedicineBatch.query.filter_by(batch_no="BATCH-NEW-01").first()
    assert batch is not None
    assert batch.quantity == 100
    assert batch.status == "ACTIVE"


def test_receive_purchase_duplicate_prevention(app):
    comp = Company(name="Dup Pharma")
    db.session.add(comp)
    db.session.commit()

    med = Medicine(name="Dup Med", company_id=comp.company_id, batch_no="DUP-01", mfg_date=date.today(), exp_date=date.today() + timedelta(days=300), quantity=0, price=10.0)
    supp = Supplier(name="Beta Suppliers", contact="9988776655")
    db.session.add_all([med, supp])
    db.session.commit()

    p = Purchase(supplier_id=supp.supplier_id, medicine_id=med.medicine_id, quantity=20, cost_price=5.0, total=100.0, invoice_no="INV-DUP-1", status="Pending")
    db.session.add(p)
    db.session.commit()

    # First receive succeeds
    PurchaseService.update_status(p.purchase_id, "Received", {"batch_no": "B-DUP-1", "exp_date": date.today() + timedelta(days=365)})

    # Second receive must raise ConflictError
    with pytest.raises(ConflictError):
        PurchaseService.update_status(p.purchase_id, "Received", {"batch_no": "B-DUP-2", "exp_date": date.today() + timedelta(days=365)})


def test_supplier_service_crud_lifecycle(app):
    # Create supplier
    supp = SupplierService.create_supplier({
        "name": "Gamma Pharmaceuticals",
        "contact": "9811223344",
        "email": "gamma@pharma.com",
        "address": "45 Industrial Area",
        "lead_time_days": 3
    })
    assert supp.supplier_id is not None
    assert supp.name == "Gamma Pharmaceuticals"
    assert supp.contact == "9811223344"

    # List suppliers
    suppliers = SupplierService.list_suppliers()
    assert any(s["supplier_id"] == supp.supplier_id for s in suppliers)

    # Update supplier
    updated = SupplierService.update_supplier(supp.supplier_id, {"contact": "9999999999"})
    assert updated.contact == "9999999999"

    # Soft delete supplier
    SupplierService.delete_supplier(supp.supplier_id)
    assert supp.is_active is False

