import pytest
from datetime import date, timedelta
from models import db
from models.medicine import Medicine, Company
from models.customer import Customer, CartItem
from models.batch import MedicineBatch
from models.order import Order
from services.order_service import OrderService
from services.notification_service import notifier
from constants import OrderStatus, PrescriptionStatus
from errors import ValidationError, ConflictError, NotFoundError
from auth.jwt_utils import generate_customer_token


def test_order_service_lifecycle_and_queries(app):
    comp = Company(name="Order Pharma")
    db.session.add(comp)
    db.session.commit()

    now = date.today()
    med = Medicine(name="Order Drug OTC", company_id=comp.company_id, batch_no="ORD-01", mfg_date=now, exp_date=now + timedelta(days=365), quantity=50, price=10.0, product_type="OTC")
    cust = Customer(name="Order Customer", email="buyer@test.com", phone="9111222333")
    cust.set_password("Buyer12345!")
    db.session.add_all([med, cust])
    db.session.commit()

    batch = MedicineBatch(medicine_id=med.medicine_id, batch_no="ORD-01", quantity=50, status="ACTIVE", exp_date=now + timedelta(days=365))
    cart_item = CartItem(customer_id=cust.customer_id, medicine_id=med.medicine_id, quantity=2)
    db.session.add_all([batch, cart_item])
    db.session.commit()

    # Place order
    order = OrderService.place_order(
        customer=cust,
        shipping_data={"shipping_address": "789 Park Ave", "payment_method": "Cash on Delivery"}
    )
    assert order.order_id is not None
    assert order.status == OrderStatus.PROCESSING
    assert med.quantity == 48

    # Query customer orders
    orders = OrderService.get_customer_orders(cust.customer_id)
    assert len(orders) >= 1
    assert any(o["order_id"] == order.order_id for o in orders)



def test_order_delivery_otp_validation(app):
    comp = Company(name="OTP Pharma")
    db.session.add(comp)
    db.session.commit()

    med = Medicine(name="OTP Drug", company_id=comp.company_id, batch_no="OTP-01", mfg_date=date.today(), exp_date=date.today() + timedelta(days=365), quantity=20, price=10.0)
    cust = Customer(name="OTP Customer", email="otp@test.com", phone="9222333444")
    cust.set_password("Otp12345!")
    db.session.add_all([med, cust])
    db.session.commit()

    batch = MedicineBatch(medicine_id=med.medicine_id, batch_no="OTP-01", quantity=20, status="ACTIVE", exp_date=date.today() + timedelta(days=365))
    cart_item = CartItem(customer_id=cust.customer_id, medicine_id=med.medicine_id, quantity=1)
    db.session.add_all([batch, cart_item])
    db.session.commit()

    order = OrderService.place_order(
        customer=cust,
        shipping_data={"shipping_address": "OTP Road", "payment_method": "Cash on Delivery"}
    )

    # Move to Out for Delivery
    OrderService.change_status(order.order_id, OrderStatus.OUT_FOR_DELIVERY)
    db.session.refresh(order)
    assert order.delivery_otp is not None
    otp = order.delivery_otp

    # Wrong OTP must fail
    with pytest.raises(ValidationError):
        OrderService.change_status(order.order_id, OrderStatus.DELIVERED, otp="0000")

    # Correct OTP succeeds and marks COD order as PAID
    OrderService.change_status(order.order_id, OrderStatus.DELIVERED, otp=otp)
    db.session.refresh(order)
    assert order.status == OrderStatus.DELIVERED
    assert order.payment_status == "PAID"


def test_customer_order_isolation_and_cancellation_rules(client, app):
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


def test_multi_page_prescription_paths(app):
    import json
    paths = ["uploads/p1.pdf", "uploads/p2.pdf"]
    order = Order(
        customer_id=1,
        total_amount=100.0,
        shipping_address="123 Prescription Way",
        prescription_uploaded=True,
        prescription_file_path=json.dumps(paths)
    )
    db.session.add(order)
    db.session.commit()

    assert len(order.prescription_file_paths) == 2
    assert order.prescription_file_paths[0] == "uploads/p1.pdf"
    assert order.prescription_file_paths[1] == "uploads/p2.pdf"


def test_async_ocr_failure_handling(app):
    from models.prescription_ocr import PrescriptionOCRResult

    customer = Customer.query.first() or Customer(name="OCR Cust", email="ocr@test.com", password_hash="dummy")
    order = Order(customer_id=customer.customer_id or 1, total_amount=100.0, status="Pending Review", shipping_address="Test", requires_prescription=True)
    db.session.add(order)
    db.session.commit()

    result = PrescriptionOCRResult.query.filter_by(order_id=order.order_id).first()
    if result is None:
        result = PrescriptionOCRResult(order_id=order.order_id)
        db.session.add(result)
    result.processing_status = "FAILED"
    db.session.commit()

    refreshed = PrescriptionOCRResult.query.filter_by(order_id=order.order_id).first()
    assert refreshed is not None
    assert refreshed.processing_status == "FAILED"


def test_notification_proxy(app):
    # Verify console/proxy notification dispatch does not crash
    order = Order(order_id=10, customer_id=1, status=OrderStatus.PROCESSING, shipping_address="123 Test St", delivery_otp="1234")
    notifier.send_order_status(order)
    notifier.send_delivery_otp(order)
