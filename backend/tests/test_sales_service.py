import pytest
from datetime import date, timedelta
from models import db
from models.medicine import Medicine, Company
from models.batch import MedicineBatch, SaleBatchAllocation
from models.sale import Sale, SaleItem
from services.sales_service import SalesService
from services.invoice_service import InvoiceService
from errors import InsufficientStockError, ValidationError


def test_multi_item_sale(app):
    comp = Company(name="Sales Test Pharma")
    db.session.add(comp)
    db.session.commit()

    now = date.today()
    med1 = Medicine(
        name="Sale Drug A", company_id=comp.company_id, batch_no="S-01",
        mfg_date=now - timedelta(days=30), exp_date=now + timedelta(days=365),
        quantity=50, price=10.0
    )
    med2 = Medicine(
        name="Sale Drug B", company_id=comp.company_id, batch_no="S-02",
        mfg_date=now - timedelta(days=30), exp_date=now + timedelta(days=365),
        quantity=30, price=20.0
    )
    db.session.add_all([med1, med2])
    db.session.commit()

    b1 = MedicineBatch(medicine_id=med1.medicine_id, batch_no="S-01", quantity=50, status="ACTIVE", exp_date=now + timedelta(days=365))
    b2 = MedicineBatch(medicine_id=med2.medicine_id, batch_no="S-02", quantity=30, status="ACTIVE", exp_date=now + timedelta(days=365))
    db.session.add_all([b1, b2])
    db.session.commit()

    sale = SalesService.create_sale(
        cashier_id=1, customer_name="Retail Customer",
        items=[
            {"medicine_id": med1.medicine_id, "quantity": 5},
            {"medicine_id": med2.medicine_id, "quantity": 2}
        ]
    )

    assert sale.sale_id is not None
    assert sale.total == 90.0
    assert len(sale.items) == 2
    assert med1.quantity == 45
    assert med2.quantity == 28


def test_multi_item_sale_atomic_rollback(app):
    comp = Company(name="Rollback Pharma")
    db.session.add(comp)
    db.session.commit()

    now = date.today()
    med1 = Medicine(name="In Stock Drug", company_id=comp.company_id, batch_no="RB-01", mfg_date=now, exp_date=now + timedelta(days=300), quantity=10, price=10.0)
    med2 = Medicine(name="Short Stock Drug", company_id=comp.company_id, batch_no="RB-02", mfg_date=now, exp_date=now + timedelta(days=300), quantity=2, price=25.0)
    db.session.add_all([med1, med2])
    db.session.commit()

    b1 = MedicineBatch(medicine_id=med1.medicine_id, batch_no="RB-01", quantity=10, status="ACTIVE", exp_date=now + timedelta(days=300))
    b2 = MedicineBatch(medicine_id=med2.medicine_id, batch_no="RB-02", quantity=2, status="ACTIVE", exp_date=now + timedelta(days=300))
    db.session.add_all([b1, b2])
    db.session.commit()

    initial_sales_count = Sale.query.count()
    initial_items_count = SaleItem.query.count()
    initial_allocations = SaleBatchAllocation.query.count()

    # Attempt selling 5 of med1 (available) and 5 of med2 (only 2 available)
    with pytest.raises(InsufficientStockError):
        SalesService.create_sale(
            cashier_id=1,
            customer_name="Failing Customer",
            items=[
                {"medicine_id": med1.medicine_id, "quantity": 5},
                {"medicine_id": med2.medicine_id, "quantity": 5}
            ]
        )

    # Verify zero partial writes
    assert Sale.query.count() == initial_sales_count
    assert SaleItem.query.count() == initial_items_count
    assert SaleBatchAllocation.query.count() == initial_allocations

    # Verify stock restored/untouched
    db.session.refresh(med1)
    db.session.refresh(b1)
    assert med1.quantity == 10
    assert b1.quantity == 10


def test_invoice_pdf_generation(app):
    comp = Company(name="Invoice Pharma")
    db.session.add(comp)
    db.session.commit()

    now = date.today()
    med = Medicine(name="Invoice Test Med", company_id=comp.company_id, batch_no="INV-B1", mfg_date=now, exp_date=now + timedelta(days=365), quantity=100, price=15.0)
    db.session.add(med)
    db.session.commit()

    batch = MedicineBatch(medicine_id=med.medicine_id, batch_no="INV-B1", quantity=100, status="ACTIVE", exp_date=now + timedelta(days=365))
    db.session.add(batch)
    db.session.commit()

    sale = SalesService.create_sale(
        cashier_id=1,
        customer_name="PDF Customer",
        items=[{"medicine_id": med.medicine_id, "quantity": 2}]
    )

    pdf_bytes = InvoiceService.generate_pdf(sale)
    assert pdf_bytes is not None
    assert len(pdf_bytes) > 0
    assert pdf_bytes.startswith(b"%PDF")


def test_sales_invalid_inputs(app):
    comp = Company(name="Val Test Co")
    db.session.add(comp)
    db.session.commit()
    med = Medicine(name="Val Med", company_id=comp.company_id, batch_no="V1", mfg_date=date.today(), exp_date=date.today() + timedelta(days=100), quantity=10, price=5.0)
    db.session.add(med)
    db.session.commit()

    with pytest.raises(ValidationError):
        SalesService.create_sale(cashier_id=1, customer_name="Empty Cart", items=[])

    with pytest.raises(ValidationError):
        SalesService.create_sale(cashier_id=1, customer_name="Negative Qty", items=[{"medicine_id": med.medicine_id, "quantity": -5}])

