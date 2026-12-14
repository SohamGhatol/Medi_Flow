from flask import Blueprint, request, jsonify, send_file
import os
from models.order import Order
from auth.decorators import token_required, role_required
from constants import Role
from services.order_service import OrderService
from errors import NotFoundError, ValidationError

staff_order_bp = Blueprint('staff_orders', __name__)


@staff_order_bp.route('/online-orders', methods=['GET'])
@token_required
def get_online_orders(current_user):
    """Get all online customer orders (Staff/Admin access)"""
    filters = {
        'status': request.args.get('status'),
        'requires_review': request.args.get('requires_review', type=bool),
        'start_date': request.args.get('start_date'),
        'end_date': request.args.get('end_date'),
        'search': request.args.get('search'),
    }
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)

    data = OrderService.list_orders_for_staff(filters, page=page, per_page=per_page)
    return jsonify(data), 200


@staff_order_bp.route('/online-orders/<int:order_id>', methods=['GET'])
@token_required
def get_online_order_detail(current_user, order_id):
    """Get detailed order information for staff"""
    order_detail = OrderService.get_order_detail_for_staff(order_id)
    return jsonify(order_detail), 200


@staff_order_bp.route('/online-orders/<int:order_id>/prescription', methods=['GET'])
@token_required
def view_prescription(current_user, order_id):
    """View uploaded prescription file with multi-page support"""
    order = OrderService.get_order_model(order_id)

    paths = order.prescription_file_paths
    if not paths:
        raise NotFoundError('No prescription uploaded')

    page = request.args.get('page', 0, type=int)
    if page < 0 or page >= len(paths):
        page = 0
    target_path = paths[page]

    if not os.path.exists(target_path):
        raise NotFoundError('Prescription file not found on disk')

    return send_file(target_path)


@staff_order_bp.route('/online-orders/<int:order_id>/review-prescription', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def review_prescription(current_user, order_id):
    """Approve or reject prescription (Admin only)"""
    data = request.get_json() or {}
    action = data.get('action')
    notes = data.get('notes', '')

    order = OrderService.review_prescription(
        order_id=order_id,
        reviewer_id=current_user.user_id,
        action=action,
        notes=notes
    )

    return jsonify({
        'message': f'Prescription {action}d successfully',
        'order_status': order.status,
        'prescription_status': order.prescription_status
    }), 200


@staff_order_bp.route('/online-orders/<int:order_id>/ocr', methods=['GET'])
@token_required
def get_ocr_results(current_user, order_id):
    """Get the OCR results for a prescription order"""
    rescan = request.args.get('rescan', '').lower() == 'true'
    data = OrderService.get_ocr_results(order_id, rescan=rescan)
    return jsonify(data), 200


@staff_order_bp.route('/online-orders/<int:order_id>/ocr/rescan', methods=['POST'])
@token_required
def rescan_ocr_results(current_user, order_id):
    """Force re-run AI OCR analysis on prescription"""
    data = OrderService.get_ocr_results(order_id, rescan=True)
    return jsonify(data), 200


@staff_order_bp.route('/online-orders/<int:order_id>/ocr/confirm', methods=['POST'])
@token_required
def confirm_ocr_results(current_user, order_id):
    """Confirm or update OCR extractions (Manual Verification)"""
    OrderService.verify_ocr_results(order_id)
    return jsonify({'message': 'OCR results verified successfully'}), 200


@staff_order_bp.route('/online-orders/<int:order_id>/status', methods=['PUT'])
@token_required
def update_order_status(current_user, order_id):
    """Update order status through OrderService state machine"""
    data = request.get_json() or {}
    new_status = data.get('status')
    if not new_status:
        raise ValidationError('Status required')

    order = OrderService.change_status(
        order_id=order_id,
        new_status=new_status,
        staff_id=current_user.user_id,
        notes=data.get('notes'),
        otp=data.get('otp')
    )

    return jsonify({
        'message': 'Order status updated successfully',
        'order_id': order.order_id,
        'status': order.status
    }), 200


@staff_order_bp.route('/online-orders/<int:order_id>/add-note', methods=['POST'])
@token_required
def add_staff_note(current_user, order_id):
    """Add staff note to order"""
    data = request.get_json() or {}
    note = data.get('note')
    if not note:
        raise ValidationError('Note required')

    updated_notes = OrderService.add_staff_note(order_id, current_user.username, note)
    return jsonify({'message': 'Note added successfully', 'staff_notes': updated_notes}), 200


@staff_order_bp.route('/online-orders/stats', methods=['GET'])
@token_required
def get_order_stats(current_user):
    """Get online order statistics"""
    stats = OrderService.get_order_stats()
    return jsonify(stats), 200


@staff_order_bp.route('/online-orders/<int:order_id>/regenerate-otp', methods=['POST'])
@token_required
def regenerate_order_otp(current_user, order_id):
    """Regenerate delivery OTP"""
    OrderService.regenerate_otp(order_id)
    return jsonify({'message': 'OTP regenerated successfully'}), 200
