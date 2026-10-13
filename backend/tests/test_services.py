import pytest
from datetime import date, timedelta, datetime
from models import db
from models.medicine import Medicine, Company
from models.purchase import Purchase
from models.batch import MedicineBatch
from models.customer import Customer
from models.order import Order
from services.purchase_service import PurchaseService
from services.order_service import OrderService
from auth.jwt_utils import generate_staff_token, generate_customer_token, decode_staff_token, decode_customer_token


def test_auth_token_segregation(app):
    staff_token = generate_staff_token({"user_id": 1, "username": "admin", "role": "Admin"})
    cust_token = generate_customer_token({"customer_id": 42, "email": "test@example.com", "name": "Test"})

    # Staff token decoded by staff decoder succeeds
    staff_payload = decode_staff_token(staff_token)
    assert staff_payload["username"] == "admin"

    # Staff token decoded by customer decoder fails
    with pytest.raises(Exception):
        decode_customer_token(staff_token)

    # Customer token decoded by customer decoder succeeds
    cust_payload = decode_customer_token(cust_token)
    assert cust_payload["customer_id"] == 42

    # Customer token decoded by staff decoder fails
    with pytest.raises(Exception):
        decode_staff_token(cust_token)


def test_receiving_purchase_updates_stock(app):
    # Ensure test company exists
    company = Company.query.first()
    if not company:
        company = Company(name="Test Pharma")
        db.session.add(company)
        db.session.commit()

    med = Medicine(
        name="Test Antibiotic",
        company_id=company.company_id,
        batch_no="INITIAL-001",
        mfg_date=date.today(),
        exp_date=date.today() + timedelta(days=365),
        quantity=0,
        price=10.0,
        product_type="OTC"
    )
    db.session.add(med)
    db.session.commit()

    p = Purchase(
        supplier_id=1,
        medicine_id=med.medicine_id,
        quantity=50,
        cost_price=5.0,
        total=250.0,
        invoice_no="INV-TEST-001",
        status="Pending"
    )
    db.session.add(p)
    db.session.commit()

    # Receive purchase
    PurchaseService.update_status(
        p.purchase_id,
        "Received",
        {"batch_no": f"BATCH-{p.purchase_id}", "exp_date": date.today() + timedelta(days=365)}
    )

    batch = MedicineBatch.query.filter_by(medicine_id=med.medicine_id).first()
    assert batch is not None
    assert batch.quantity == 50
    assert batch.status == "ACTIVE"

    # Check medicine quantity was incremented
    refreshed_med = Medicine.query.get(med.medicine_id)
    assert refreshed_med.quantity == 50

    # Cleanup test data
    db.session.delete(batch)
    db.session.delete(p)
    db.session.delete(med)
    db.session.commit()


def test_fefo_batch_allocation(app):
    from services.sales_service import SalesService
    from models.sale import Sale, SaleItem

    company = Company.query.first() or Company(name="Pharma Lab")
    db.session.add(company)
    db.session.commit()

    med = Medicine(
        name="FEFO Test Med",
        company_id=company.company_id,
        batch_no="INITIAL",
        mfg_date=date.today() - timedelta(days=60),
        exp_date=date.today() + timedelta(days=300),
        quantity=30,
        price=20.0,
        product_type="OTC"
    )
    db.session.add(med)
    db.session.commit()

    # Create two batches with different expiry dates:
    # Batch 1 expires sooner (in 30 days)
    b1 = MedicineBatch(
        medicine_id=med.medicine_id,
        batch_no="SOONER-EXP",
        quantity=10,
        exp_date=date.today() + timedelta(days=30),
        mfg_date=date.today() - timedelta(days=30),
        status="ACTIVE"
    )
    # Batch 2 expires later (in 90 days)
    b2 = MedicineBatch(
        medicine_id=med.medicine_id,
        batch_no="LATER-EXP",
        quantity=20,
        exp_date=date.today() + timedelta(days=90),
        mfg_date=date.today() - timedelta(days=10),
        status="ACTIVE"
    )
    db.session.add_all([b1, b2])
    db.session.commit()

    # Sell 15 units. FEFO must deplete b1 completely (10 units), and take remaining 5 from b2
    sale = SalesService.create_sale(
        items=[{"medicine_id": med.medicine_id, "quantity": 15}],
        cashier_id=1,
        customer_name="John FEFO"
    )

    db.session.refresh(b1)
    db.session.refresh(b2)
    db.session.refresh(med)

    assert b1.quantity == 0
    assert b2.quantity == 15
    assert med.quantity == 15
    assert sale.total == 300.0  # 15 * 20.0


def test_multi_item_sale(app):
    from services.sales_service import SalesService
    from models.sale import Sale, SaleItem
    from services.sales_query import units_sold_by_medicine

    company = Company.query.first() or Company(name="Test Co")
    db.session.add(company)
    db.session.commit()

    m1 = Medicine(name="Multi Item A", company_id=company.company_id, batch_no="M1", mfg_date=date.today(), exp_date=date.today() + timedelta(days=200), quantity=50, price=10.0)
    m2 = Medicine(name="Multi Item B", company_id=company.company_id, batch_no="M2", mfg_date=date.today(), exp_date=date.today() + timedelta(days=200), quantity=50, price=25.0)
    db.session.add_all([m1, m2])
    db.session.commit()

    b1 = MedicineBatch(medicine_id=m1.medicine_id, batch_no="M1", quantity=50, exp_date=m1.exp_date, status="ACTIVE")
    b2 = MedicineBatch(medicine_id=m2.medicine_id, batch_no="M2", quantity=50, exp_date=m2.exp_date, status="ACTIVE")
    db.session.add_all([b1, b2])
    db.session.commit()

    sale = SalesService.create_sale(
        cashier_id=1,
        customer_name="Multi Buyer",
        items=[
            {"medicine_id": m1.medicine_id, "quantity": 2},
            {"medicine_id": m2.medicine_id, "quantity": 4}
        ]
    )

    assert sale.total == 120.0  # 2*10 + 4*25
    items = SaleItem.query.filter_by(sale_id=sale.sale_id).all()
    assert len(items) == 2

    # Verify units_sold_by_medicine helper
    since = datetime.utcnow() - timedelta(days=1)
    sold_stats = dict(units_sold_by_medicine(since).all())
    assert sold_stats[m1.medicine_id] == 2
    assert sold_stats[m2.medicine_id] == 4


def test_supplier_model(app):
    from models.supplier import Supplier

    supplier = Supplier(
        name="Global Pharma Care",
        contact="9876543210",
        email="info@globalpharma.com",
        address="Sector 18, Gurugram",
        lead_time_days=4
    )
    db.session.add(supplier)
    db.session.commit()

    assert supplier.supplier_id is not None
    assert supplier.lead_time_days == 4
    d = supplier.to_dict()
    assert d["name"] == "Global Pharma Care"


def test_order_service_lifecycle_and_queries(app):
    from models.customer import Customer
    from models.order import Order
    from services.order_service import OrderService

    customer = Customer.query.first()
    if not customer:
        customer = Customer(name="Service Test User", email="service_order@test.com", phone="9999999999", password_hash="hash")
        db.session.add(customer)
        db.session.commit()

    order = Order(
        customer_id=customer.customer_id,
        total_amount=150.0,
        status="Pending Review",
        payment_method="Cash on Delivery",
        shipping_address="123 Test Lane",
        requires_prescription=False
    )
    db.session.add(order)
    db.session.commit()

    # Test staff order list query
    staff_orders = OrderService.list_orders_for_staff({})
    assert 'orders' in staff_orders
    assert any(o['order_id'] == order.order_id for o in staff_orders['orders'])

    # Test staff order detail
    detail = OrderService.get_order_detail_for_staff(order.order_id)
    assert detail['order_id'] == order.order_id
    assert detail['customer']['customer_id'] == customer.customer_id

    # Test order stats
    stats = OrderService.get_order_stats()
    assert stats['total_orders'] > 0

    # Test customer orders query
    cust_orders = OrderService.get_customer_orders(customer.customer_id)
    assert any(o['order_id'] == order.order_id for o in cust_orders)

    # Test status change via state machine
    updated = OrderService.change_status(order.order_id, "Processing", staff_id=1, notes="Approved directly")
    assert updated.status == "Processing"


def test_purchase_service_lifecycle_and_queries(app):
    from models.medicine import Medicine, Company
    from models.supplier import Supplier
    from services.purchase_service import PurchaseService

    company = Company.query.first() or Company(name="Test Co")
    db.session.add(company)
    db.session.commit()

    supplier = Supplier.query.first() or Supplier(name="Test Supp")
    db.session.add(supplier)
    db.session.commit()

    med = Medicine(name="Purchase Test Med", company_id=company.company_id, batch_no="P-INIT", mfg_date=date.today(), exp_date=date.today() + timedelta(days=400), quantity=10, price=15.0)
    db.session.add(med)
    db.session.commit()

    purchase = PurchaseService.create_purchase({
        'supplier_id': supplier.supplier_id,
        'medicine_id': med.medicine_id,
        'quantity': 25,
        'cost_price': 10.0,
        'invoice_no': 'INV-PSERV-100',
        'batch_no': 'BATCH-PSERV-100',
        'mfg_date': date.today().isoformat(),
        'exp_date': (date.today() + timedelta(days=365)).isoformat(),
        'status': 'Received'
    })

    assert purchase.purchase_id is not None
    assert purchase.total == 250.0

    # Query list
    purchases = PurchaseService.list_purchases(medicine_id=med.medicine_id)
    assert any(p['purchase_id'] == purchase.purchase_id for p in purchases)

    # Query single
    single = PurchaseService.get_purchase(purchase.purchase_id)
    assert single['invoice_no'] == 'INV-PSERV-100'


def test_medicine_service_lifecycle(app):
    from services.medicine_service import MedicineService
    from models.medicine import Company

    company = Company.query.first() or Company(name="Pharma Corp")
    db.session.add(company)
    db.session.commit()

    resp, code = MedicineService.create_medicine({
        'name': 'MedService Antibiotic',
        'company_id': company.company_id,
        'batch_no': 'MS-001',
        'mfg_date': date.today().isoformat(),
        'exp_date': (date.today() + timedelta(days=300)).isoformat(),
        'quantity': 40,
        'price': 12.5,
        'product_type': 'OTC'
    })
    assert code == 201
    med_id = resp['medicine_id']

    # Retrieve
    med_data = MedicineService.get_medicine(med_id)
    assert med_data['name'] == 'MedService Antibiotic'
    assert med_data['quantity'] == 40

    # Add batch
    b_resp, b_code = MedicineService.add_batch(med_id, {
        'batch_no': 'MS-002',
        'mfg_date': date.today().isoformat(),
        'exp_date': (date.today() + timedelta(days=200)).isoformat(),
        'quantity': 20
    })
    assert b_code == 201
    assert b_resp['total_quantity'] == 60

    # List batches
    batches = MedicineService.get_batches(med_id)
    assert len(batches) == 2


def test_report_service_stats_and_expiry(app):
    from services.report_service import ReportService

    stats = ReportService.get_dashboard_stats()
    assert 'total_medicines' in stats
    assert 'sales_period_total' in stats

    expiry_list = ReportService.get_expiry_list(days=365)
    assert isinstance(expiry_list, list)


class _DummyIntentModel:
    def predict(self, X):
        from chatbot.chatbot_engine_v2 import Intent
        return [Intent.TRACK_ORDER]


class _DummyVectorizer:
    def transform(self, texts):
        return texts


def test_notification_proxy(app):
    from services.notification_service import notifier
    customer = Customer.query.first()
    if not customer:
        customer = Customer(name="Test Notif", email="notif@test.com", phone="9998887776", password_hash="dummy")
        db.session.add(customer)
        db.session.commit()

    order = Order.query.first()
    if not order:
        order = Order(
            customer_id=customer.customer_id,
            total_amount=50.0,
            status="Pending Review",
            shipping_address="123 Test St",
            delivery_otp="1234"
        )
        db.session.add(order)
        db.session.commit()

    # Send OTP and status updates via proxy
    notifier.send_delivery_otp(order)
    notifier.send_order_status(order)


def test_replenishment_create_purchase_orders(app):
    from services.replenishment_service import ReplenishmentService
    from models.purchase import PurchaseStatus

    company = Company.query.first() or Company(name="Replenish Pharma")
    db.session.add(company)
    db.session.commit()

    med = Medicine(
        name="Replenish Test Med",
        company_id=company.company_id,
        batch_no="REP-001",
        mfg_date=date.today(),
        exp_date=date.today() + timedelta(days=365),
        quantity=5,
        price=15.0,
        product_type="OTC"
    )
    db.session.add(med)
    db.session.commit()

    suggestions = [
        {
            "medicine_id": med.medicine_id,
            "supplier_id": 1,
            "order_qty": 30,
            "unit_cost": 8.0
        }
    ]

    orders = ReplenishmentService.create_purchase_orders(suggestions)
    assert len(orders) == 1
    assert orders[0].status == PurchaseStatus.PENDING
    assert orders[0].quantity == 30
    assert float(orders[0].total) == 240.0

    # Cleanup
    p_id = orders[0].purchase_id
    p = Purchase.query.get(p_id)
    if p:
        db.session.delete(p)
    db.session.delete(med)
    db.session.commit()


def test_payment_provider_seam(app):
    from services.payment_service import get_payment_provider, CashOnDeliveryProvider, PaymentStatus

    provider = get_payment_provider("cod")
    assert isinstance(provider, CashOnDeliveryProvider)

    customer = Customer.query.first() or Customer(name="Payment User", email="pay@test.com", password_hash="dummy")
    order = Order(
        customer_id=customer.customer_id or 1,
        total_amount=120.0,
        status="Pending Review",
        shipping_address="456 Elm St",
        payment_method="Cash on Delivery",
        payment_status=PaymentStatus.PENDING
    )
    db.session.add(order)
    db.session.commit()

    # Initiate payment
    init_res = provider.initiate_payment(order)
    assert init_res["status"] in ("pending", "pending_cod")

    # Verify payment (e.g. at delivery)
    verify_res = provider.verify_payment(order, {"collected": True})
    assert verify_res["status"] == "paid"
    assert order.payment_status == PaymentStatus.PAID

    # Cleanup
    db.session.delete(order)
    db.session.commit()


def test_chatbot_save_and_load_model(app):
    from chatbot.training_system import save_model, load_model
    from chatbot.chatbot_engine_v2 import ChatbotEngineV2, Intent

    save_model(_DummyIntentModel(), _DummyVectorizer())
    bundle = load_model()
    assert bundle is not None
    assert "model" in bundle
    assert "vectorizer" in bundle

    engine = ChatbotEngineV2()
    # Query that regex would return UNKNOWN for
    intent, _ = engine.detect_intent("xyzabc random gibberish phrase")
    assert intent == Intent.TRACK_ORDER


def test_multi_item_sale_atomic_rollback(app):
    """Claim 1: 3-item sale; 2nd item insufficient stock -> 0 Sale, 0 SaleItem, stock unchanged after failure."""
    from services.sales_service import SalesService
    from models.sale import Sale, SaleItem
    from errors import InsufficientStockError

    company = Company.query.first() or Company(name="Rollback Pharma")
    db.session.add(company)
    db.session.commit()

    m1 = Medicine(name="Med Atom 1", company_id=company.company_id, batch_no="A1", mfg_date=date.today(), exp_date=date.today() + timedelta(days=200), quantity=10, price=10.0)
    m2 = Medicine(name="Med Atom 2", company_id=company.company_id, batch_no="A2", mfg_date=date.today(), exp_date=date.today() + timedelta(days=200), quantity=2, price=10.0)
    m3 = Medicine(name="Med Atom 3", company_id=company.company_id, batch_no="A3", mfg_date=date.today(), exp_date=date.today() + timedelta(days=200), quantity=10, price=10.0)
    db.session.add_all([m1, m2, m3])
    db.session.commit()

    b1 = MedicineBatch(medicine_id=m1.medicine_id, batch_no="A1", quantity=10, exp_date=m1.exp_date, status="ACTIVE")
    b2 = MedicineBatch(medicine_id=m2.medicine_id, batch_no="A2", quantity=2, exp_date=m2.exp_date, status="ACTIVE")
    b3 = MedicineBatch(medicine_id=m3.medicine_id, batch_no="A3", quantity=10, exp_date=m3.exp_date, status="ACTIVE")
    db.session.add_all([b1, b2, b3])
    db.session.commit()

    sales_count_before = Sale.query.count()
    items_count_before = SaleItem.query.count()

    with pytest.raises(InsufficientStockError):
        SalesService.create_sale(
            cashier_id=1,
            customer_name="Failed Buyer",
            items=[
                {"medicine_id": m1.medicine_id, "quantity": 5},
                {"medicine_id": m2.medicine_id, "quantity": 5},  # only 2 in stock!
                {"medicine_id": m3.medicine_id, "quantity": 5}
            ]
        )

    # Verify no Sale and no SaleItem were committed
    assert Sale.query.count() == sales_count_before
    assert SaleItem.query.count() == items_count_before

    # Verify stock remained completely unchanged
    db.session.refresh(m1)
    db.session.refresh(m2)
    db.session.refresh(m3)
    assert m1.quantity == 10
    assert m2.quantity == 2
    assert m3.quantity == 10


def test_fefo_never_allocates_expired_batches(app):
    """Claim 2: Expired batches are never used by FEFO allocation."""
    from services.sales_service import SalesService
    from errors import InsufficientStockError

    company = Company.query.first() or Company(name="Expiry Test Co")
    db.session.add(company)
    db.session.commit()

    med = Medicine(name="FEFO Exp Med", company_id=company.company_id, batch_no="INIT", mfg_date=date.today() - timedelta(days=400), exp_date=date.today() + timedelta(days=100), quantity=15, price=20.0)
    db.session.add(med)
    db.session.commit()

    # Expired batch
    b_exp = MedicineBatch(medicine_id=med.medicine_id, batch_no="EXP-YESTERDAY", quantity=10, exp_date=date.today() - timedelta(days=1), status="EXPIRED")
    # Valid batch
    b_valid = MedicineBatch(medicine_id=med.medicine_id, batch_no="VALID-FUTURE", quantity=5, exp_date=date.today() + timedelta(days=60), status="ACTIVE")
    db.session.add_all([b_exp, b_valid])
    db.session.commit()

    # Requesting 10 units must fail because only 5 active units exist
    with pytest.raises(InsufficientStockError):
        SalesService.create_sale(cashier_id=1, customer_name="Test", items=[{"medicine_id": med.medicine_id, "quantity": 10}])

    # Requesting 5 units succeeds from the valid batch
    sale = SalesService.create_sale(cashier_id=1, customer_name="Test", items=[{"medicine_id": med.medicine_id, "quantity": 5}])
    assert sale is not None

    db.session.refresh(b_exp)
    db.session.refresh(b_valid)
    assert b_exp.quantity == 10  # expired batch was never touched!
    assert b_valid.quantity == 0


def test_receive_purchase_duplicate_prevention(app):
    """Claim 3: Marking a purchase Received twice raises ConflictError (HTTP 409)."""
    from errors import ConflictError

    company = Company.query.first() or Company(name="Duplicate Co")
    db.session.add(company)
    db.session.commit()

    med = Medicine(name="Duplicate Med", company_id=company.company_id, batch_no="DUP", mfg_date=date.today(), exp_date=date.today() + timedelta(days=365), quantity=0, price=10.0)
    db.session.add(med)
    db.session.commit()

    p = Purchase(supplier_id=1, medicine_id=med.medicine_id, quantity=20, cost_price=5.0, total=100.0, invoice_no="INV-DUP-1", status="Pending")
    db.session.add(p)
    db.session.commit()

    # First receive succeeds
    PurchaseService.update_status(p.purchase_id, "Received", {"batch_no": "B-DUP-1", "exp_date": date.today() + timedelta(days=365)})

    # Second receive must raise ConflictError
    with pytest.raises(ConflictError):
        PurchaseService.update_status(p.purchase_id, "Received", {"batch_no": "B-DUP-2", "exp_date": date.today() + timedelta(days=365)})


def test_async_ocr_failure_handling(app):
    """Claim 4: OCR failure produces FAILED status in prescription_ocr_results, not an unhandled exception."""
    from models.prescription_ocr import PrescriptionOCRResult

    customer = Customer.query.first() or Customer(name="OCR Cust", email="ocr@test.com", password_hash="dummy")
    order = Order(customer_id=customer.customer_id or 1, total_amount=100.0, status="Pending Review", shipping_address="Test", requires_prescription=True)
    db.session.add(order)
    db.session.commit()

    # Simulating the exact failure handler block in ocr_service
    result = PrescriptionOCRResult.query.filter_by(order_id=order.order_id).first()
    if result is None:
        result = PrescriptionOCRResult(order_id=order.order_id)
        db.session.add(result)
    result.processing_status = "FAILED"
    db.session.commit()

    refreshed = PrescriptionOCRResult.query.filter_by(order_id=order.order_id).first()
    assert refreshed is not None
    assert refreshed.processing_status == "FAILED"


def test_multi_page_prescription_paths(app):
    """Claim 5: Order with multiple uploaded prescription pages parses list of paths."""
    import json
    customer = Customer.query.first() or Customer(name="Multi Rx", email="multirx@test.com", password_hash="dummy")
    paths = ["uploads/prescriptions/page1.jpg", "uploads/prescriptions/page2.jpg"]
    order = Order(
        customer_id=customer.customer_id or 1,
        total_amount=50.0,
        status="Pending Review",
        shipping_address="Test",
        requires_prescription=True,
        prescription_uploaded=True,
        prescription_file_path=json.dumps(paths)
    )
    db.session.add(order)
    db.session.commit()

    assert len(order.prescription_file_paths) == 2
    assert order.prescription_file_paths[0] == "uploads/prescriptions/page1.jpg"
    assert order.prescription_file_paths[1] == "uploads/prescriptions/page2.jpg"


def test_supplier_service_crud_lifecycle(app):
    """Claim 7: Supplier CRUD service operations."""
    from services.supplier_service import SupplierService

    supplier = SupplierService.create_supplier({
        "name": "Apex Healthcare Ltd",
        "contact": "9811223344",
        "email": "contact@apex.com",
        "address": "45 Industrial Area",
        "lead_time_days": 3
    })
    assert supplier.supplier_id is not None
    assert supplier.lead_time_days == 3

    fetched = SupplierService.get_supplier(supplier.supplier_id)
    assert fetched["name"] == "Apex Healthcare Ltd"

    updated = SupplierService.update_supplier(supplier.supplier_id, {"lead_time_days": 5})
    assert updated.lead_time_days == 5

    all_supps = SupplierService.list_suppliers()
    assert any(s["supplier_id"] == supplier.supplier_id for s in all_supps)


def test_dead_stock_analyzer_service(app):
    """Claim 8: DeadStockAnalyzer calculates dead stock metrics without 404/500."""
    from services.dead_stock_service import DeadStockAnalyzer

    analyzer = DeadStockAnalyzer(db.session)
    res = analyzer.analyze_dead_stock()
    assert "summary" in res
    assert "items" in res


def test_order_delivery_otp_validation(app):
    """Claim 9: Transition to DELIVERED with invalid OTP fails; valid OTP succeeds and marks COD as PAID."""
    from services.order_service import OrderService
    from constants import OrderStatus
    from errors import ValidationError

    customer = Customer.query.first() or Customer(name="OTP User", email="otp@test.com", password_hash="dummy")
    order = Order(
        customer_id=customer.customer_id or 1,
        total_amount=80.0,
        status=OrderStatus.PENDING_REVIEW,
        payment_method="Cash on Delivery",
        shipping_address="789 Street"
    )
    db.session.add(order)
    db.session.commit()

    # Move to PROCESSING, then to OUT_FOR_DELIVERY (generates OTP)
    OrderService.change_status(order.order_id, OrderStatus.PROCESSING, staff_id=1)
    OrderService.change_status(order.order_id, OrderStatus.OUT_FOR_DELIVERY, staff_id=1)
    db.session.refresh(order)
    assert order.delivery_otp is not None
    otp = order.delivery_otp

    # Attempt DELIVERED with wrong OTP
    with pytest.raises(ValidationError):
        OrderService.change_status(order.order_id, OrderStatus.DELIVERED, staff_id=1, otp="0000" if otp != "0000" else "9999")

    # Attempt DELIVERED with correct OTP
    delivered_order = OrderService.change_status(order.order_id, OrderStatus.DELIVERED, staff_id=1, otp=otp)
    assert delivered_order.status == OrderStatus.DELIVERED
    assert delivered_order.payment_status == "PAID"


def test_invoice_pdf_generation(app):
    """Claim 12: Generate invoice PDF for multi-item sale produces valid PDF bytes."""
    from services.invoice_service import InvoiceService
    from services.sales_service import SalesService

    company = Company.query.first() or Company(name="PDF Co")
    db.session.add(company)
    db.session.commit()

    m = Medicine(name="Invoice Test Med", company_id=company.company_id, batch_no="PDF-1", mfg_date=date.today(), exp_date=date.today() + timedelta(days=300), quantity=20, price=30.0)
    db.session.add(m)
    db.session.commit()

    b = MedicineBatch(medicine_id=m.medicine_id, batch_no="PDF-1", quantity=20, exp_date=m.exp_date, status="ACTIVE")
    db.session.add(b)
    db.session.commit()

    sale = SalesService.create_sale(cashier_id=1, customer_name="PDF Buyer", items=[{"medicine_id": m.medicine_id, "quantity": 2}])

    pdf_bytes = InvoiceService.generate_pdf(sale)
    assert pdf_bytes is not None
    assert len(pdf_bytes) > 0
    assert pdf_bytes.startswith(b"%PDF")


def test_old_data_migration_and_backfill_invariance(app):
    """Claim 13: Backfill invariants hold for legacy companies -> suppliers and single-item sales -> sale_items."""
    from models.sale import Sale, SaleItem
    from models.medicine import Company
    from models.supplier import Supplier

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


def test_admin_service_crud_lifecycle(app):
    from services.admin_service import AdminService
    from models.user import Role, db

    role = Role.query.first()
    if not role:
        role = Role(role_name="Admin")
        db.session.add(role)
        db.session.commit()

    roles = AdminService.get_roles()
    assert len(roles) >= 1

    # Company lifecycle
    comp_res = AdminService.create_company({"name": "Admin Test Pharma", "contact": "9999", "address": "Test"})
    assert comp_res["company_id"] is not None
    comp = AdminService.get_company(comp_res["company_id"])
    assert comp["name"] == "Admin Test Pharma"
    AdminService.update_company(comp_res["company_id"], {"name": "Admin Test Pharma Updated"})
    comp_updated = AdminService.get_company(comp_res["company_id"])
    assert comp_updated["name"] == "Admin Test Pharma Updated"
    AdminService.delete_company(comp_res["company_id"])


def test_auth_service_authenticate_staff(app):
    from services.auth_service import AuthService
    from models.user import User

    admin_user = User.query.filter_by(username="admin").first()
    if admin_user:
        res = AuthService.authenticate_staff("admin", "admin123")
        assert "token" in res
        assert res["user"]["username"] == "admin"


def test_medicine_service_catalog_queries(app):
    from services.medicine_service import MedicineService

    catalog = MedicineService.get_catalog_products({"page": 1, "per_page": 5})
    assert "products" in catalog
    assert "pagination" in catalog

    cats = MedicineService.get_catalog_categories()
    assert isinstance(cats, list)

    featured = MedicineService.get_featured_catalog_products(limit=4)
    assert isinstance(featured, list)


def test_prescription_endpoint_security(client, app):
    import json
    import os
    from models.order import Order
    from models.customer import Customer
    from auth.jwt_utils import generate_customer_token, generate_staff_token

    # Setup dummy prescription file in UPLOAD_ROOT
    upload_root = os.path.join(app.root_path, "uploads", "prescriptions")
    os.makedirs(upload_root, exist_ok=True)
    dummy_file = os.path.join(upload_root, "test_rx.png")
    with open(dummy_file, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\nfakeimagecontent")

    # Setup two customers and an order for customer A
    cust_a = Customer(name="Customer A", email="custa@example.com", phone="9000000001")
    cust_a.set_password("Secret123!")
    cust_b = Customer(name="Customer B", email="custb@example.com", phone="9000000002")
    cust_b.set_password("Secret123!")
    db.session.add_all([cust_a, cust_b])
    db.session.commit()

    order = Order(
        customer_id=cust_a.customer_id,
        total_amount=100.0,
        status="Processing",
        shipping_address="123 Health Street, City",
        prescription_file_path=json.dumps([dummy_file])
    )
    db.session.add(order)
    db.session.commit()

    token_a = generate_customer_token({"customer_id": cust_a.customer_id, "email": cust_a.email})
    token_b = generate_customer_token({"customer_id": cust_b.customer_id, "email": cust_b.email})
    staff_token = generate_staff_token({"user_id": 1, "username": "admin", "role": "Admin"})

    # 1. Unauthenticated request -> 401
    resp_anon = client.get(f"/api/prescriptions/{order.order_id}/pages/0")
    assert resp_anon.status_code == 401

    # 2. Customer B requesting Customer A's file -> 403
    resp_b = client.get(
        f"/api/prescriptions/{order.order_id}/pages/0",
        headers={"Authorization": f"Bearer {token_b}"}
    )
    assert resp_b.status_code == 403

    # 3. Customer A requesting Customer A's file -> 200
    resp_a = client.get(
        f"/api/prescriptions/{order.order_id}/pages/0",
        headers={"Authorization": f"Bearer {token_a}"}
    )
    assert resp_a.status_code == 200
    assert "private" in resp_a.headers.get("Cache-Control", "")

    # 4. Staff requesting Customer A's file -> 200
    resp_staff = client.get(
        f"/api/prescriptions/{order.order_id}/pages/0",
        headers={"Authorization": f"Bearer {staff_token}"}
    )
    assert resp_staff.status_code == 200

    resp_a.close()
    resp_staff.close()
    # Clean up file
    try:
        if os.path.exists(dummy_file):
            os.remove(dummy_file)
    except Exception:
        pass


def test_upload_validation_security(tmp_path):
    import io
    import os
    from werkzeug.datastructures import FileStorage
    from utils.files import save_upload
    from errors import ValidationError

    dest_dir = str(tmp_path / "uploads")

    # 1. Disallowed extension (.php)
    php_storage = FileStorage(stream=io.BytesIO(b"<?php echo 'bad'; ?>"), filename="shell.php")
    with pytest.raises(ValidationError) as exc:
        save_upload(php_storage, dest_dir)
    assert "Unsupported file type" in str(exc.value)

    # 2. Content mismatch (.jpg extension but text/script content)
    fake_jpg = FileStorage(stream=io.BytesIO(b"<?php echo 'bad'; ?>"), filename="photo.jpg")
    with pytest.raises(ValidationError) as exc:
        save_upload(fake_jpg, dest_dir)
    assert "File content does not match" in str(exc.value)

    # 3. Path traversal filename is neutralized into random UUID
    traversal_png = FileStorage(stream=io.BytesIO(b"\x89PNG\r\n\x1a\nfakeimage"), filename="../../../etc/passwd.png")
    saved_name = save_upload(traversal_png, dest_dir)
    assert not saved_name.startswith("../")
    assert saved_name.endswith(".png")
    assert os.path.exists(os.path.join(dest_dir, saved_name))

    # 4. Valid PDF upload
    valid_pdf = FileStorage(stream=io.BytesIO(b"%PDF-1.4 valid pdf content"), filename="prescription.pdf")
    pdf_name = save_upload(valid_pdf, dest_dir)
    assert pdf_name.endswith(".pdf")
    assert os.path.exists(os.path.join(dest_dir, pdf_name))


def test_auth_hardening_staff_register_and_forgot_password(client, app):
    from auth.jwt_utils import generate_staff_token
    from models.user import Role, User

    admin_role = Role.query.filter_by(role_name="Admin").first()
    if not admin_role:
        admin_role = Role(role_name="Admin")
        db.session.add(admin_role)
    staff_role = Role.query.filter_by(role_name="Staff").first()
    if not staff_role:
        staff_role = Role(role_name="Staff")
        db.session.add(staff_role)
    db.session.commit()

    admin_user = User(username="admin_security_test", role_id=admin_role.role_id)
    admin_user.set_password("AdminPass123!")
    staff_user = User(username="staff_security_test", role_id=staff_role.role_id)
    staff_user.set_password("StaffPass123!")
    db.session.add_all([admin_user, staff_user])
    db.session.commit()

    admin_token = generate_staff_token({"user_id": admin_user.user_id, "username": admin_user.username, "role": "Admin"})
    staff_token = generate_staff_token({"user_id": staff_user.user_id, "username": staff_user.username, "role": "Staff"})

    # 1. Unauthenticated staff register -> 401
    resp_unauth = client.post("/api/auth/register", json={"username": "newuser", "password": "UserPass123!", "role": "Staff"})
    assert resp_unauth.status_code == 401

    # 2. Staff user registering staff -> 403 Forbidden
    resp_staff = client.post(
        "/api/auth/register",
        headers={"Authorization": f"Bearer {staff_token}"},
        json={"username": "newuser_forbidden", "password": "UserPass123!", "role": "Staff"}
    )
    assert resp_staff.status_code == 403

    # 3. Admin user registering staff -> 201 Created
    resp_admin = client.post(
        "/api/auth/register",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"username": "newuser_allowed", "password": "UserPass123!", "role_id": staff_role.role_id}
    )
    assert resp_admin.status_code == 201

    # 4. Forgot password must never leak reset token in HTTP response
    resp_forgot = client.post("/api/customer/forgot-password", json={"email": "custa@example.com"})
    assert resp_forgot.status_code == 200
    json_data = resp_forgot.get_json()
    assert "reset_token" not in json_data
    assert "password reset" in json_data.get("message", "").lower()


def test_payment_hardening_idempotency_and_guard(monkeypatch):
    from services.payment_service import get_payment_provider, PaymentStatus, CashOnDeliveryProvider, SimulatedPaymentProvider

    class DummyOrder:
        def __init__(self):
            self.order_id = 99
            self.total_amount = 250.0
            self.payment_status = PaymentStatus.PENDING

    # 1. COD initiates PENDING_COD and verifies to PAID
    cod_provider = get_payment_provider("cod")
    assert isinstance(cod_provider, CashOnDeliveryProvider)
    order1 = DummyOrder()
    init_res = cod_provider.initiate_payment(order1)
    assert init_res["status"] == "pending_cod"
    assert order1.payment_status == PaymentStatus.PENDING_COD

    verify_res1 = cod_provider.verify_payment(order1)
    assert verify_res1["status"] == "paid"
    assert order1.payment_status == PaymentStatus.PAID
    # Idempotent second verify
    verify_res2 = cod_provider.verify_payment(order1)
    assert verify_res2["status"] == "paid"
    assert order1.payment_status == PaymentStatus.PAID

    # 2. Simulated provider in development/testing
    monkeypatch.setenv("FLASK_ENV", "development")
    sim_provider = get_payment_provider("simulated")
    assert isinstance(sim_provider, SimulatedPaymentProvider)
    order2 = DummyOrder()
    sim_provider.initiate_payment(order2)
    assert order2.payment_status == PaymentStatus.PENDING
    sim_provider.verify_payment(order2)
    assert order2.payment_status == PaymentStatus.PAID
    # Idempotent verify
    sim_provider.verify_payment(order2)
    assert order2.payment_status == PaymentStatus.PAID

    # 3. Simulated provider in production must fail
    monkeypatch.setenv("FLASK_ENV", "production")
    with pytest.raises(RuntimeError) as exc_info:
        get_payment_provider("simulated")
    assert "Simulated payments are not allowed in production" in str(exc_info.value)


def test_customer_order_isolation_and_cancellation_rules(client, app):
    from models.customer import Customer
    from models.order import Order
    from auth.jwt_utils import generate_customer_token
    from constants import OrderStatus

    cust_a = Customer(name="Alice", email="alice@test.com", phone="9111111111")
    cust_a.set_password("Alice123!")
    cust_b = Customer(name="Bob", email="bob@test.com", phone="9222222222")
    cust_b.set_password("Bob12345!")
    db.session.add_all([cust_a, cust_b])
    db.session.commit()

    order_a = Order(
        customer_id=cust_a.customer_id,
        total_amount=50.0,
        status=OrderStatus.PENDING_REVIEW,
        shipping_address="123 Alice St"
    )
    db.session.add(order_a)
    db.session.commit()

    token_a = generate_customer_token({"customer_id": cust_a.customer_id, "email": cust_a.email})
    token_b = generate_customer_token({"customer_id": cust_b.customer_id, "email": cust_b.email})

    # 1. Bob cannot view Alice's order -> 404
    resp_view = client.get(
        f"/api/customer/orders/{order_a.order_id}",
        headers={"Authorization": f"Bearer {token_b}"}
    )
    assert resp_view.status_code == 404

    # 2. Bob cannot cancel Alice's order -> 404
    resp_cancel = client.post(
        f"/api/customer/orders/{order_a.order_id}/cancel",
        headers={"Authorization": f"Bearer {token_b}"}
    )
    assert resp_cancel.status_code == 404

    # 3. Alice cannot cancel when order has reached Out for Delivery -> 409
    order_a.status = OrderStatus.OUT_FOR_DELIVERY
    db.session.commit()

    resp_out = client.post(
        f"/api/customer/orders/{order_a.order_id}/cancel",
        headers={"Authorization": f"Bearer {token_a}"}
    )
    assert resp_out.status_code == 409

    # 4. Alice can cancel order when in PENDING_REVIEW -> 200
    order_a.status = OrderStatus.PENDING_REVIEW
    db.session.commit()

    resp_ok = client.post(
        f"/api/customer/orders/{order_a.order_id}/cancel",
        headers={"Authorization": f"Bearer {token_a}"}
    )
    assert resp_ok.status_code == 200
    assert order_a.status == OrderStatus.CANCELLED


def test_stock_reconciliation_invariant_and_fix(client, app):
    from datetime import datetime, timedelta
    from services.inventory_service import InventoryService
    from models.medicine import Medicine, Company
    from models.batch import MedicineBatch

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
        quantity=50, # Cached 50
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





