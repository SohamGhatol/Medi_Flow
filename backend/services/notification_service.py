import logging
import smtplib
from abc import ABC, abstractmethod
from email.message import EmailMessage

from flask import current_app

logger = logging.getLogger(__name__)


class BaseNotifier(ABC):
    @abstractmethod
    def send(self, to: str, subject: str, body: str) -> None:
        pass

    def send_delivery_otp(self, order):
        if not order.customer or not order.customer.email:
            return
        self._safe(
            order.customer.email,
            "Your delivery OTP",
            f"Your OTP for order #{order.order_id} is {order.delivery_otp}. Share it only with the delivery person."
        )

    def send_order_status(self, order):
        if not order.customer or not order.customer.email:
            return
        self._safe(
            order.customer.email,
            f"Order #{order.order_id} update",
            f"Your order status is now: {order.status}"
        )

    def _safe(self, to, subject, body):
        try:
            self.send(to, subject, body)
        except Exception:
            logger.exception("Notification failed for %s", to)  # never fail the business operation


class ConsoleNotifier(BaseNotifier):
    def send(self, to, subject, body):
        logger.info("[NOTIFY] to=%s subject=%s body=%s", to, subject, body)


class SmtpNotifier(BaseNotifier):
    def send(self, to, subject, body):
        cfg = current_app.config
        if not cfg.get("SMTP_HOST") or not cfg.get("SMTP_USER"):
            logger.warning("SMTP not configured, falling back to console notification")
            logger.info("[NOTIFY] to=%s subject=%s body=%s", to, subject, body)
            return

        msg = EmailMessage()
        msg["From"] = cfg.get("MAIL_FROM", "no-reply@mediflow.local")
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP(cfg["SMTP_HOST"], int(cfg.get("SMTP_PORT", 587)), timeout=10) as s:
            s.starttls()
            s.login(cfg["SMTP_USER"], cfg["SMTP_PASSWORD"])
            s.send_message(msg)


class _NotifierProxy:
    """Resolves the backend lazily so config is read inside an app context."""
    def __getattr__(self, name):
        try:
            backend_type = current_app.config.get("NOTIFIER_BACKEND", "console")
        except Exception:
            backend_type = "console"
        backend = SmtpNotifier() if backend_type == "smtp" else ConsoleNotifier()
        return getattr(backend, name)


notifier = _NotifierProxy()
