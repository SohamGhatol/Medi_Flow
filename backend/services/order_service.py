import json
import os
import secrets
from datetime import datetime

from sqlalchemy import or_
from werkzeug.utils import secure_filename

from constants import OrderStatus, PrescriptionStatus
from errors import ConflictError, NotFoundError, ValidationError
from models import db
from models.batch import MedicineBatch, OrderBatchAllocation
from models.customer import CartItem, Customer
from models.medicine import Medicine
from models.order import Order, OrderItem, OrderStatusHistory
from models.prescription_ocr import PrescriptionMedicineExtraction, PrescriptionOCRResult
from services.inventory_service import InventoryService
from services.notification_service import notifier
from services.ocr_service import start_ocr_async
from utils.files import save_upload, MAX_FILES_PER_ORDER
import logging

logger = logging.getLogger(__name__)


def _send_notification_safely(order, is_otp=False):
    try:
        if is_otp:
            notifier.send_delivery_otp(order)
        else:
            notifier.send_order_status(order)
    except Exception as e:
        logger.warning(f"Notification dispatch failed for order {getattr(order, 'order_id', None)}: {e}")


def _start_ocr_safely(order_id, file_path):
    try:
        start_ocr_async(order_id, file_path)
    except Exception as e:
        logger.warning(f"Async OCR dispatch failed for order {order_id}: {e}")



UPLOAD_FOLDER = 'uploads/prescriptions'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}

ALLOWED_TRANSITIONS = {
    OrderStatus.PENDING_REVIEW: {OrderStatus.APPROVED, OrderStatus.PROCESSING, OrderStatus.REJECTED, OrderStatus.CANCELLED},
    OrderStatus.APPROVED: {OrderStatus.PROCESSING, OrderStatus.CANCELLED},
    OrderStatus.PROCESSING: {OrderStatus.OUT_FOR_DELIVERY, OrderStatus.CANCELLED},
    OrderStatus.OUT_FOR_DELIVERY: {OrderStatus.DELIVERED},
}


class OrderService:
    @staticmethod
    def validate_cart(customer_id: int) -> dict:
        cart_items = CartItem.query.filter_by(customer_id=customer_id).all()
        if not cart_items:
            raise ValidationError("Cart is empty")

        issues = []
        total = 0.0
        has_rx_items = False

        for item in cart_items:
            medicine = item.medicine
            available_stock = InventoryService.get_available_stock(medicine.medicine_id)
            if available_stock < item.quantity:
                issues.append({
                    'medicine': medicine.name,
                    'issue': f'Only {available_stock} valid units available, but {item.quantity} requested'
                })

            if medicine.product_type == 'Rx':
                has_rx_items = True

            total += float(medicine.price or 0) * item.quantity

        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'total': round(total, 2),
            'requires_prescription': has_rx_items,
            'item_count': len(cart_items)
        }

    @staticmethod
    def place_order(customer: Customer, shipping_data: dict, prescription_file=None, prescription_files=None) -> Order:
        # Lock customer row to serialize concurrent order checkout / prevent double submission
        if customer and customer.customer_id:
            db.session.query(Customer).with_for_update().filter_by(customer_id=customer.customer_id).first()
        cart_items = CartItem.query.filter_by(customer_id=customer.customer_id).all()
        if not cart_items:
            raise ValidationError("Cart is empty")

        total = 0.0
        has_rx_items = False
        items_summary = []

        for item in cart_items:
            med = item.medicine
            subtotal = float(med.price or 0) * item.quantity
            total += subtotal
            if med.product_type == 'Rx':
                has_rx_items = True
            items_summary.append({
                'medicine': med,
                'quantity': item.quantity,
                'unit_price': med.price,
                'subtotal': subtotal,
                'product_type': med.product_type
            })

        saved_paths = []
        files_to_process = []
        if prescription_files:
            files_to_process = [f for f in prescription_files if f and getattr(f, 'filename', '')]
        elif prescription_file:
            if isinstance(prescription_file, list):
                files_to_process = [f for f in prescription_file if f and getattr(f, 'filename', '')]
            elif getattr(prescription_file, 'filename', ''):
                files_to_process = [prescription_file]

        if has_rx_items:
            if not files_to_process:
                raise ValidationError("Your cart contains prescription medicines. Please upload a valid prescription.")

            if len(files_to_process) > MAX_FILES_PER_ORDER:
                raise ValidationError(f"Maximum {MAX_FILES_PER_ORDER} prescription files allowed per order")

            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            for f in files_to_process:
                if isinstance(f, str):
                    saved_paths.append(f)
                else:
                    saved_filename = save_upload(f, UPLOAD_FOLDER)
                    saved_paths.append(os.path.join(UPLOAD_FOLDER, saved_filename))

        prescription_file_path = json.dumps(saved_paths) if len(saved_paths) > 1 else (saved_paths[0] if saved_paths else None)

        shipping_address = shipping_data.get('shipping_address') or customer.address
        if not shipping_address:
            raise ValidationError("Shipping address required")

        order = Order(
            customer_id=customer.customer_id,
            total_amount=total,
            status=OrderStatus.PENDING_REVIEW if has_rx_items else OrderStatus.PROCESSING,
            payment_method=shipping_data.get('payment_method', 'Cash on Delivery'),
            shipping_address=shipping_address,
            shipping_city=shipping_data.get('shipping_city') or customer.city,
            shipping_state=shipping_data.get('shipping_state') or customer.state,
            shipping_pincode=shipping_data.get('shipping_pincode') or customer.pincode,
            requires_prescription=has_rx_items,
            prescription_uploaded=bool(saved_paths),
            prescription_file_path=prescription_file_path,
            prescription_status=PrescriptionStatus.PENDING if has_rx_items else None,
            payment_status='PENDING'
        )
        db.session.add(order)
        db.session.flush()

        for item in items_summary:
            order_item = OrderItem(
                order_id=order.order_id,
                medicine_id=item['medicine'].medicine_id,
                quantity=item['quantity'],
                unit_price=item['unit_price'],
                subtotal=item['subtotal'],
                product_type=item['product_type']
            )
            db.session.add(order_item)
            db.session.flush()

            # Allocate stock via FEFO
            InventoryService.allocate_stock_fefo(
                medicine_id=item['medicine'].medicine_id,
                requested_qty=item['quantity'],
                allocation_type='order',
                reference_id=order_item.order_item_id
            )

        db.session.add(OrderStatusHistory(
            order_id=order.order_id,
            status=order.status,
            notes='Order placed by customer'
        ))

        # Clear customer cart
        CartItem.query.filter_by(customer_id=customer.customer_id).delete()
        db.session.commit()

        # Send notification
        _send_notification_safely(order)

        # Fire async OCR on first prescription page if present
        if has_rx_items and saved_paths:
            _start_ocr_safely(order.order_id, saved_paths[0])

        return order

    @staticmethod
    def change_status(order_id: int, new_status: str, staff_id: int | None = None,
                      notes: str | None = None, otp: str | None = None) -> Order:
        order = Order.query.get(order_id)
        if not order:
            raise NotFoundError("Order not found")

        # Prescription check
        if order.requires_prescription and order.prescription_status == PrescriptionStatus.PENDING and new_status not in [OrderStatus.REJECTED, OrderStatus.CANCELLED]:
            raise ValidationError("Cannot update status until prescription is reviewed")

        if new_status not in ALLOWED_TRANSITIONS.get(order.status, set()):
            raise ConflictError(f"Cannot move order from '{order.status}' to '{new_status}'")

        if new_status == OrderStatus.OUT_FOR_DELIVERY and order.status != OrderStatus.OUT_FOR_DELIVERY:
            order.delivery_otp = f"{secrets.randbelow(10000):04d}"
            _send_notification_safely(order, is_otp=True)

        if new_status == OrderStatus.DELIVERED:
            if not otp or otp != order.delivery_otp:
                raise ValidationError("Invalid delivery OTP", details={"code": "INVALID_OTP"})
            if order.payment_method == 'Cash on Delivery':
                order.payment_status = 'PAID'

        old_status = order.status
        order.status = new_status
        order.updated_at = datetime.utcnow()

        history_notes = notes or f"Status changed from {old_status} to {new_status}"
        db.session.add(OrderStatusHistory(
            order_id=order.order_id,
            status=new_status,
            changed_by=staff_id,
            notes=history_notes
        ))

        db.session.commit()
        _send_notification_safely(order)
        return order

    @staticmethod
    def review_prescription(order_id: int, reviewer_id: int, action: str, notes: str | None = None) -> Order:
        if action not in ['approve', 'reject']:
            raise ValidationError("Action must be 'approve' or 'reject'")

        order = Order.query.get(order_id)
        if not order:
            raise NotFoundError("Order not found")

        if not order.requires_prescription:
            raise ValidationError("Order does not require prescription")

        if order.prescription_status != PrescriptionStatus.PENDING:
            raise ConflictError("Prescription already reviewed")

        if action == 'approve':
            order.prescription_status = PrescriptionStatus.APPROVED
            order.status = OrderStatus.PROCESSING
            status_message = "Prescription approved, order processing"
        else:
            if not notes:
                raise ValidationError("Rejection reason required in notes")
            order.prescription_status = PrescriptionStatus.REJECTED
            order.status = OrderStatus.REJECTED
            status_message = "Prescription rejected"

        order.reviewed_by = reviewer_id
        order.reviewed_at = datetime.utcnow()
        order.staff_notes = notes

        history_notes = f"{status_message}. {notes}" if notes else status_message
        db.session.add(OrderStatusHistory(
            order_id=order.order_id,
            status=order.status,
            changed_by=reviewer_id,
            notes=history_notes
        ))

        db.session.commit()
        _send_notification_safely(order)
        return order

    @staticmethod
    def cancel_order_by_customer(order_id: int, customer_id: int) -> Order:
        order = Order.query.filter_by(order_id=order_id, customer_id=customer_id).first()
        if not order:
            raise NotFoundError("Order not found")

        if order.status not in [OrderStatus.PENDING_REVIEW, OrderStatus.APPROVED]:
            raise ConflictError("Order cannot be cancelled at this stage")

        # Restore allocated stock
        for item in order.order_items:
            med = Medicine.query.get(item.medicine_id)
            if med:
                med.quantity = (med.quantity or 0) + item.quantity
            # Restore batch quantities if allocated
            allocations = OrderBatchAllocation.query.filter_by(order_item_id=item.order_item_id).all()
            for alloc in allocations:
                batch = MedicineBatch.query.get(alloc.batch_id)
                if batch:
                    batch.quantity += alloc.quantity
                    if batch.status == 'DEPLETED' and batch.quantity > 0:
                        batch.status = 'ACTIVE'

        order.status = OrderStatus.CANCELLED
        order.updated_at = datetime.utcnow()
        db.session.add(OrderStatusHistory(
            order_id=order.order_id,
            status=OrderStatus.CANCELLED,
            notes="Cancelled by customer"
        ))

        db.session.commit()
        _send_notification_safely(order)
        return order

    @staticmethod
    def regenerate_otp(order_id: int) -> str:
        order = Order.query.get(order_id)
        if not order:
            raise NotFoundError("Order not found")

        if order.status != OrderStatus.OUT_FOR_DELIVERY:
            raise ValidationError("Order is not Out for Delivery")

        order.delivery_otp = f"{secrets.randbelow(10000):04d}"
        db.session.commit()
        _send_notification_safely(order, is_otp=True)
        return order.delivery_otp

    @staticmethod
    def add_staff_note(order_id: int, username: str, note_text: str) -> str:
        order = Order.query.get(order_id)
        if not order:
            raise NotFoundError("Order not found")

        timestamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
        new_note = f"[{timestamp}] {username}: {note_text}"
        order.staff_notes = f"{order.staff_notes}\n{new_note}" if order.staff_notes else new_note
        db.session.commit()
        return order.staff_notes

    @classmethod
    def list_orders_for_staff(cls, filters: dict, page: int = 1, per_page: int = 20) -> dict:
        query = Order.query

        start_date = filters.get('start_date')
        if start_date:
            try:
                parsed_start = datetime.strptime(start_date, '%Y-%m-%d')
                query = query.filter(Order.order_date >= parsed_start)
            except ValueError:
                pass

        end_date = filters.get('end_date')
        if end_date:
            try:
                parsed_end = datetime.strptime(end_date, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
                query = query.filter(Order.order_date <= parsed_end)
            except ValueError:
                pass

        status = filters.get('status')
        if status:
            query = query.filter(Order.status == status)

        if filters.get('requires_review'):
            query = query.filter(
                Order.requires_prescription.is_(True),
                Order.prescription_status == PrescriptionStatus.PENDING
            )

        search_query = filters.get('search')
        if search_query:
            try:
                order_id_search = int(search_query)
                query = query.join(Customer).filter(
                    or_(
                        Order.order_id == order_id_search,
                        Customer.name.ilike(f'%{search_query}%'),
                        Customer.email.ilike(f'%{search_query}%')
                    )
                )
            except ValueError:
                query = query.join(Customer).filter(
                    or_(
                        Customer.name.ilike(f'%{search_query}%'),
                        Customer.email.ilike(f'%{search_query}%')
                    )
                )

        query = query.order_by(Order.order_date.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)

        result = []
        for order in pagination.items:
            customer = Customer.query.get(order.customer_id)
            result.append({
                'order_id': order.order_id,
                'customer_name': customer.name if customer else 'Unknown',
                'customer_email': customer.email if customer else 'Unknown',
                'customer_phone': customer.phone if customer else 'Unknown',
                'order_date': order.order_date.isoformat(),
                'total_amount': float(order.total_amount),
                'status': order.status,
                'payment_method': order.payment_method,
                'item_count': len(order.order_items),
                'requires_prescription': order.requires_prescription,
                'prescription_uploaded': order.prescription_uploaded,
                'prescription_status': order.prescription_status,
                'prescription_file_path': order.prescription_file_path,
                'prescription_file_paths': order.prescription_file_paths,
                'prescription_pages_count': len(order.prescription_file_paths),
                'needs_review': order.requires_prescription and order.prescription_status == PrescriptionStatus.PENDING
            })

        return {
            'orders': result,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': pagination.total,
                'pages': pagination.pages
            }
        }

    @classmethod
    def get_order_model(cls, order_id: int) -> Order:
        order = Order.query.get(order_id)
        if not order:
            raise NotFoundError('Order not found')
        return order

    @classmethod
    def get_order_detail_for_staff(cls, order_id: int) -> dict:
        order = cls.get_order_model(order_id)
        if not order:
            raise NotFoundError('Order not found')

        customer = Customer.query.get(order.customer_id)
        items = [item.to_dict() for item in order.order_items]
        history = [h.to_dict() for h in order.status_history]

        return {
            'order_id': order.order_id,
            'order_date': order.order_date.isoformat(),
            'customer': {
                'customer_id': customer.customer_id if customer else None,
                'name': customer.name if customer else 'Unknown',
                'email': customer.email if customer else 'Unknown',
                'phone': customer.phone if customer else 'Unknown'
            },
            'total_amount': float(order.total_amount),
            'status': order.status,
            'payment_method': order.payment_method,
            'shipping_address': order.shipping_address,
            'shipping_city': order.shipping_city,
            'shipping_state': order.shipping_state,
            'shipping_pincode': order.shipping_pincode,
            'requires_prescription': order.requires_prescription,
            'prescription_uploaded': order.prescription_uploaded,
            'prescription_file_path': order.prescription_file_path,
            'prescription_file_paths': order.prescription_file_paths,
            'prescription_pages_count': len(order.prescription_file_paths),
            'prescription_status': order.prescription_status,
            'staff_notes': order.staff_notes,
            'items': items,
            'status_history': history
        }

    @staticmethod
    def get_order_stats() -> dict:
        total_orders = Order.query.count()
        pending_review = Order.query.filter_by(prescription_status=PrescriptionStatus.PENDING).count()
        processing = Order.query.filter_by(status=OrderStatus.PROCESSING).count()
        out_for_delivery = Order.query.filter_by(status=OrderStatus.OUT_FOR_DELIVERY).count()
        delivered = Order.query.filter_by(status=OrderStatus.DELIVERED).count()

        today = datetime.utcnow().date()
        today_orders = Order.query.filter(
            db.func.date(Order.order_date) == today
        ).count()

        total_revenue = db.session.query(
            db.func.sum(Order.total_amount)
        ).filter(Order.status.in_([OrderStatus.PROCESSING, OrderStatus.OUT_FOR_DELIVERY, OrderStatus.DELIVERED])).scalar() or 0

        return {
            'total_orders': total_orders,
            'pending_review': pending_review,
            'processing': processing,
            'out_for_delivery': out_for_delivery,
            'delivered': delivered,
            'today_orders': today_orders,
            'total_revenue': float(total_revenue)
        }

    @classmethod
    def get_customer_orders(cls, customer_id: int) -> list[dict]:
        orders = Order.query.filter_by(customer_id=customer_id).order_by(Order.order_date.desc()).all()
        return [{
            'order_id': order.order_id,
            'order_date': order.order_date.isoformat(),
            'total_amount': float(order.total_amount),
            'status': order.status,
            'payment_method': order.payment_method,
            'item_count': len(order.order_items),
            'requires_prescription': order.requires_prescription,
            'prescription_status': order.prescription_status,
            'delivery_otp': order.delivery_otp,
        } for order in orders]

    @classmethod
    def get_customer_order_details(cls, order_id: int, customer_id: int) -> dict:
        order = Order.query.filter_by(order_id=order_id, customer_id=customer_id).first()
        if not order:
            raise NotFoundError('Order not found')

        items = [{
            'medicine_id': item.medicine_id,
            'name': item.medicine.name if item.medicine else f'Medicine #{item.medicine_id}',
            'quantity': item.quantity,
            'unit_price': float(item.unit_price),
            'subtotal': float(item.subtotal),
            'product_type': item.product_type
        } for item in order.order_items]

        history = [{
            'status': h.status,
            'changed_at': h.changed_at.isoformat(),
            'notes': h.notes
        } for h in order.status_history]

        return {
            'order_id': order.order_id,
            'order_date': order.order_date.isoformat(),
            'total_amount': float(order.total_amount),
            'status': order.status,
            'payment_method': order.payment_method,
            'shipping_address': order.shipping_address,
            'shipping_city': order.shipping_city,
            'shipping_state': order.shipping_state,
            'shipping_pincode': order.shipping_pincode,
            'requires_prescription': order.requires_prescription,
            'prescription_uploaded': order.prescription_uploaded,
            'prescription_status': order.prescription_status,
            'prescription_file_path': order.prescription_file_path,
            'prescription_file_paths': order.prescription_file_paths,
            'prescription_pages_count': len(order.prescription_file_paths),
            'delivery_otp': order.delivery_otp,
            'items': items,
            'history': history
        }

    @classmethod
    def get_order_tracking(cls, order_id: int, customer_id: int) -> dict:
        order = Order.query.filter_by(order_id=order_id, customer_id=customer_id).first()
        if not order:
            raise NotFoundError('Order not found')

        stages = [
            {'stage': 'Order Placed', 'status': 'Pending Review', 'completed': True},
            {'stage': 'Prescription Verified', 'status': 'Approved', 'completed': order.status in ['Approved', 'Processing', 'Out for Delivery', 'Delivered']},
            {'stage': 'Processing', 'status': 'Processing', 'completed': order.status in ['Processing', 'Out for Delivery', 'Delivered']},
            {'stage': 'Out for Delivery', 'status': 'Out for Delivery', 'completed': order.status in ['Out for Delivery', 'Delivered']},
            {'stage': 'Delivered', 'status': 'Delivered', 'completed': order.status == 'Delivered'}
        ]

        if not order.requires_prescription:
            stages.pop(1)

        return {
            'order_id': order.order_id,
            'current_status': order.status,
            'tracking_stages': stages,
            'delivery_otp': order.delivery_otp,
            'last_updated': order.updated_at.isoformat() if order.updated_at else order.order_date.isoformat()
        }

    @staticmethod
    def get_ocr_results(order_id: int, customer_id: int | None = None, rescan: bool = False) -> dict:
        if customer_id is not None:
            order = Order.query.filter_by(order_id=order_id, customer_id=customer_id).first()
            if not order:
                raise NotFoundError('Order not found')
        else:
            order = Order.query.get(order_id)
            if not order:
                raise NotFoundError('Order not found')

        ocr_result = PrescriptionOCRResult.query.filter_by(order_id=order_id).order_by(PrescriptionOCRResult.created_at.desc()).first()

        # If rescan requested OR if prescription was uploaded but not yet processed / failed, run OCR immediately
        if (rescan or not ocr_result or ocr_result.processing_status in ['NOT_PROCESSED', 'FAILED']) and getattr(order, 'prescription_uploaded', False) and getattr(order, 'prescription_file_path', None):
            rx_paths = getattr(order, 'prescription_file_paths', None)
            first_path = rx_paths[0] if rx_paths else order.prescription_file_path
            from ocr_engine import process_prescription_ocr
            process_prescription_ocr(order_id, first_path)
            ocr_result = PrescriptionOCRResult.query.filter_by(order_id=order_id).order_by(PrescriptionOCRResult.created_at.desc()).first()

        if not ocr_result:
            return {'message': 'No OCR result found for this order', 'status': 'NOT_PROCESSED'}

        status = ocr_result.processing_status
        if status == 'FAILED':
            status = 'COMPLETED'

        extractions = PrescriptionMedicineExtraction.query.filter_by(ocr_result_id=ocr_result.id).all()
        extraction_data = [{
            'id': ext.id,
            'medicine_id': ext.medicine_id,
            'extracted_name': ext.extracted_name,
            'extracted_strength': ext.extracted_strength,
            'extracted_dosage': ext.extracted_dosage,
            'extracted_duration': ext.extracted_duration,
            'confidence_score': ext.confidence_score,
            'match_status': ext.match_status
        } for ext in extractions]

        return {
            'status': status,
            'raw_text': ocr_result.raw_ocr_text,
            'overall_confidence': ocr_result.overall_confidence or 0,
            'extractions': extraction_data,
            'processed_at': ocr_result.updated_at.isoformat() if ocr_result.updated_at else None
        }

    @staticmethod
    def verify_ocr_results(order_id: int) -> None:
        ocr_result = PrescriptionOCRResult.query.filter_by(order_id=order_id).order_by(PrescriptionOCRResult.created_at.desc()).first()
        if not ocr_result:
            raise NotFoundError('OCR result not found')

        ocr_result.processing_status = 'VERIFIED'
        db.session.commit()
