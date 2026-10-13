import pytest
from services.payment_service import get_payment_provider, PaymentProvider, CashOnDeliveryProvider, SimulatedPaymentProvider, PaymentStatus, PaymentService
from models.order import Order


def test_payment_provider_seam(app):
    # Default is COD provider
    provider = get_payment_provider("cod")
    assert isinstance(provider, CashOnDeliveryProvider)

    order = Order(order_id=1, total_amount=150.0, payment_status=PaymentStatus.PENDING)
    init_res = provider.initiate_payment(order)
    assert init_res["status"] == "pending_cod"
    assert order.payment_status == PaymentStatus.PENDING_COD

    verify_res = provider.verify_payment(order)
    assert verify_res["status"] == "paid"
    assert order.payment_status == PaymentStatus.PAID


def test_payment_hardening_idempotency_and_guard(monkeypatch):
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
