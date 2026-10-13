import threading
import pytest
from datetime import datetime, timedelta
from app import create_app
from config import DevelopmentConfig
from models import db
from models.medicine import Medicine, Company
from models.batch import MedicineBatch
from models.customer import Customer, CartItem
from models.supplier import Supplier
from errors import InsufficientStockError, ValidationError
from services.sales_service import SalesService
from services.order_service import OrderService
from services.purchase_service import PurchaseService
from services.inventory_service import InventoryService


@pytest.fixture(scope="module")
def pg_app():
    """Create Flask application context bound to PostgreSQL for real concurrency testing."""
    try:
        app = create_app(DevelopmentConfig)
        with app.app_context():
            # Test database connectivity
            db.session.execute(db.text("SELECT 1"))
        return app
    except Exception as e:
        pytest.skip(f"PostgreSQL concurrency test database not available: {e}")


def test_two_cashiers_cannot_oversell(pg_app):
    """stock = 5; two threads each sell 4. Exactly one must succeed."""
    with pg_app.app_context():
        comp = Company.query.first() or Company(name="Concurrency Pharma")
        if not comp.company_id:
            db.session.add(comp)
            db.session.commit()

        now = datetime.utcnow().date()
        med = Medicine(
            name=f"Concurrency POS Med {datetime.utcnow().timestamp()}",
            company_id=comp.company_id,
            batch_no="CONC-POS-01",
            mfg_date=now - timedelta(days=30),
            exp_date=now + timedelta(days=365),
            quantity=5,
            price=20.0
        )
        db.session.add(med)
        db.session.commit()

        batch = MedicineBatch(
            medicine_id=med.medicine_id,
            batch_no="CONC-POS-01",
            mfg_date=now - timedelta(days=30),
            exp_date=now + timedelta(days=365),
            quantity=5,
            status="ACTIVE"
        )
        db.session.add(batch)
        db.session.commit()
        med_id = med.medicine_id

    results = []

    def worker():
        with pg_app.app_context():
            try:
                SalesService.create_sale(
                    cashier_id=1,
                    customer_name="Concurrent Buyer",
                    items=[{"medicine_id": med_id, "quantity": 4}],
                    payment_method="Cash"
                )
                results.append("ok")
            except Exception as e:
                results.append(type(e).__name__)
            finally:
                db.session.remove()

    ts = [threading.Thread(target=worker) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()

    assert results.count("ok") == 1
    assert "InsufficientStockError" in results

    # Verify final stock and invariant
    with pg_app.app_context():
        refreshed_med = db.session.get(Medicine, med_id)
        refreshed_batch = MedicineBatch.query.filter_by(medicine_id=med_id).first()
        assert refreshed_med.quantity == 1
        assert refreshed_batch.quantity == 1

        # Invariant holds
        recon = InventoryService.get_reconciliation()
        assert not any(d['medicine_id'] == med_id for d in recon.get('discrepancies', []))


def test_two_online_orders_for_last_unit(pg_app):
    """stock = 1; two customers concurrently checkout cart with 1 unit. Exactly one must succeed."""
    with pg_app.app_context():
        comp = Company.query.first()
        now = datetime.utcnow().date()
        med = Medicine(
            name=f"Last Unit Med {datetime.utcnow().timestamp()}",
            company_id=comp.company_id,
            batch_no="LAST-UNIT-01",
            mfg_date=now - timedelta(days=30),
            exp_date=now + timedelta(days=365),
            quantity=1,
            price=50.0,
            product_type="OTC"
        )
        db.session.add(med)
        db.session.commit()

        batch = MedicineBatch(
            medicine_id=med.medicine_id,
            batch_no="LAST-UNIT-01",
            mfg_date=now - timedelta(days=30),
            exp_date=now + timedelta(days=365),
            quantity=1,
            status="ACTIVE"
        )
        db.session.add(batch)
        db.session.commit()

        # Create two separate customers with 1 item in cart
        cust_a = Customer(name="Buyer A", email=f"buyer_a_{datetime.utcnow().timestamp()}@test.com", phone="9333333331")
        cust_a.set_password("Pass12345!")
        cust_b = Customer(name="Buyer B", email=f"buyer_b_{datetime.utcnow().timestamp()}@test.com", phone="9333333332")
        cust_b.set_password("Pass12345!")
        db.session.add_all([cust_a, cust_b])
        db.session.commit()

        cart_a = CartItem(customer_id=cust_a.customer_id, medicine_id=med.medicine_id, quantity=1)
        cart_b = CartItem(customer_id=cust_b.customer_id, medicine_id=med.medicine_id, quantity=1)
        db.session.add_all([cart_a, cart_b])
        db.session.commit()

        med_id = med.medicine_id
        cust_a_id = cust_a.customer_id
        cust_b_id = cust_b.customer_id

    results = []

    def checkout_worker(customer_id):
        with pg_app.app_context():
            try:
                c = db.session.get(Customer, customer_id)
                OrderService.place_order(
                    customer=c,
                    shipping_data={"shipping_address": "Test Street", "payment_method": "Cash on Delivery"}
                )
                results.append("ok")
            except Exception as e:
                results.append(type(e).__name__)
            finally:
                db.session.remove()

    t1 = threading.Thread(target=checkout_worker, args=(cust_a_id,))
    t2 = threading.Thread(target=checkout_worker, args=(cust_b_id,))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert results.count("ok") == 1, f"Expected 1 ok, got: {results}"
    assert any(err in results for err in ["InsufficientStockError", "ValidationError", "OperationalError"]), f"Actual results: {results}"

    # Stock is now 0 and invariant holds
    with pg_app.app_context():
        refreshed_med = db.session.get(Medicine, med_id)
        assert refreshed_med.quantity == 0


def test_receive_purchase_concurrent_duplicate(pg_app):
    """Two threads call receive_purchase with identical batch_no. Exactly one must succeed."""
    with pg_app.app_context():
        med = Medicine.query.first()
        supplier = Supplier.query.filter_by(is_active=True).first()
        if not supplier:
            supplier = Supplier(name="Concurrent Supplier", phone="9988776655")
            db.session.add(supplier)
            db.session.commit()

        med_id = med.medicine_id
        supp_id = supplier.supplier_id
        duplicate_batch = f"CONC-BATCH-{datetime.utcnow().timestamp()}"

    results = []

    def receive_worker(inv_suffix):
        with pg_app.app_context():
            try:
                PurchaseService.create_purchase({
                    "supplier_id": supp_id,
                    "medicine_id": med_id,
                    "quantity": 10,
                    "cost_price": 5.0,
                    "invoice_no": f"INV-CONC-{inv_suffix}",
                    "batch_no": duplicate_batch,
                    "exp_date": (datetime.utcnow().date() + timedelta(days=180)).strftime("%Y-%m-%d"),
                    "mfg_date": (datetime.utcnow().date() - timedelta(days=30)).strftime("%Y-%m-%d"),
                    "status": "Received"
                })
                results.append("ok")
            except Exception as e:
                results.append(type(e).__name__)
            finally:
                db.session.remove()

    t1 = threading.Thread(target=receive_worker, args=(1,))
    t2 = threading.Thread(target=receive_worker, args=(2,))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert results.count("ok") == 1
    assert "ValidationError" in results


def test_double_click_place_order_same_customer(pg_app):
    """Single customer double clicks 'Place Order'. Exactly one order placed; second sees empty cart."""
    with pg_app.app_context():
        med = Medicine.query.filter(Medicine.product_type == 'OTC', Medicine.quantity >= 5).first()
        cust = Customer(name="Double Clicker", email=f"clicker_{datetime.utcnow().timestamp()}@test.com", phone="9444444444")
        cust.set_password("Click12345!")
        db.session.add(cust)
        db.session.commit()

        cart_item = CartItem(customer_id=cust.customer_id, medicine_id=med.medicine_id, quantity=1)
        db.session.add(cart_item)
        db.session.commit()

        cust_id = cust.customer_id

    results = []

    def submit_cart():
        with pg_app.app_context():
            try:
                c = db.session.get(Customer, cust_id)
                OrderService.place_order(
                    customer=c,
                    shipping_data={"shipping_address": "456 Click Ave", "payment_method": "Cash on Delivery"}
                )
                results.append("ok")
            except Exception as e:
                results.append(type(e).__name__)
                print(f"Double click caught error: {type(e).__name__}: {e}")
            finally:
                db.session.remove()

    t1 = threading.Thread(target=submit_cart)
    t2 = threading.Thread(target=submit_cart)
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert results.count("ok") == 1
    assert "ValidationError" in results
