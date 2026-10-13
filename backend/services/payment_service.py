from abc import ABC, abstractmethod


class PaymentStatus:
    PENDING = 'PENDING'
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
        return {
            "status": "pending",
            "method": "Cash on Delivery",
            "order_id": order.order_id if hasattr(order, "order_id") else None,
            "amount": float(order.total_amount) if hasattr(order, "total_amount") else 0.0
        }

    def verify_payment(self, order, _payload: dict = None) -> dict:
        if hasattr(order, "payment_status"):
            order.payment_status = PaymentStatus.PAID
        return {
            "status": "paid",
            "verified": True,
            "payment_status": PaymentStatus.PAID
        }


def get_payment_provider(provider_name: str = "cod") -> PaymentProvider:
    # Future providers like Razorpay/Stripe can be instantiated here based on provider_name
    _ = provider_name
    return CashOnDeliveryProvider()
