import logging
import threading

from flask import current_app

from models import db
from models.prescription_ocr import PrescriptionOCRResult

logger = logging.getLogger(__name__)


def start_ocr_async(order_id: int, file_path: str) -> None:
    """Fire-and-forget OCR. Runs asynchronously and never raises into the request cycle."""
    app = current_app._get_current_object()

    def _run():
        with app.app_context():
            try:
                from ocr_engine import process_prescription_ocr
                process_prescription_ocr(order_id, file_path)
            except Exception:
                logger.exception("OCR failed for order %s", order_id)
                db.session.rollback()
                result = PrescriptionOCRResult.query.filter_by(order_id=order_id).first()
                if result is None:
                    result = PrescriptionOCRResult(order_id=order_id)
                    db.session.add(result)
                result.processing_status = "FAILED"
                db.session.commit()

    threading.Thread(target=_run, name=f"ocr-order-{order_id}", daemon=True).start()
