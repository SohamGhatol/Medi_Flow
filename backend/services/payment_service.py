from abc import ABC, abstractmethod
import os


class PaymentStatus:
    PENDING = 'PENDING'
    PENDING_COD = 'PENDING_COD'
    PAID = 'PAID'
    FAILED = 'FAILED'


class PaymentProvider(ABC):
    @abstractmethod
    def initiate_payment(self, order) -> dict:
        pass

    def create_payment(self, order) -> dict:
        return self.initiate_payment(order)

    @abstractmethod
    def verify_payment(self, order, _payload: dict = None) -> dict:
        pass


class CashOnDeliveryProvider(PaymentProvider):
    def initiate_payment(self, order) -> dict:
        if hasattr(order, "payment_status"):
            order.payment_status = PaymentStatus.PENDING_COD
        return {
            "status": "pending_cod",
            "method": "Cash on Delivery",
            "order_id": getattr(order, "order_id", None),
            "amount": float(getattr(order, "total_amount", 0.0))
        }

    def verify_payment(self, order, _payload: dict = None) -> dict:
        if hasattr(order, "payment_status"):
            order.payment_status = PaymentStatus.PAID
        return {
            "status": "paid",
            "verified": True,
            "payment_status": PaymentStatus.PAID
        }


class SimulatedPaymentProvider(PaymentProvider):
    def initiate_payment(self, order) -> dict:
        if hasattr(order, "payment_status") and order.payment_status != PaymentStatus.PAID:
            order.payment_status = PaymentStatus.PENDING
        return {
            "status": "pending",
            "method": "Simulated Gateway",
            "order_id": getattr(order, "order_id", None),
            "amount": float(getattr(order, "total_amount", 0.0))
        }

    def verify_payment(self, order, _payload: dict = None) -> dict:
        # Idempotent verification
        if hasattr(order, "payment_status"):
            order.payment_status = PaymentStatus.PAID
        return {
            "status": "paid",
            "verified": True,
            "payment_status": PaymentStatus.PAID
        }


def get_payment_provider(provider_name: str | None = None) -> PaymentProvider:
    env = os.getenv("FLASK_ENV", "development").lower()
    provider = (provider_name or os.getenv("PAYMENT_PROVIDER", "cod")).lower().strip()
    if provider == "simulated":
        if env == "production":
            raise RuntimeError("Simulated payments are not allowed in production")
        return SimulatedPaymentProvider()
    return CashOnDeliveryProvider()


class PaymentService:
    @staticmethod
    def initiate(order, provider_name: str | None = None) -> dict:
        provider = get_payment_provider(provider_name)
        return provider.initiate_payment(order)

    @staticmethod
    def verify(order, payload: dict | None = None, provider_name: str | None = None) -> dict:
        provider = get_payment_provider(provider_name)
        return provider.verify_payment(order, payload)
