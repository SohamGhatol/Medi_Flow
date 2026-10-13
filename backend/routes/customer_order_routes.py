from flask import Blueprint, request, jsonify
from auth.decorators import customer_token_required
from services.order_service import OrderService

customer_order_bp = Blueprint('customer_orders', __name__)


@customer_order_bp.route('/checkout/validate', methods=['POST'])
@customer_token_required
def validate_checkout(current_customer):
    """Validate cart before checkout"""
    validation_result = OrderService.validate_cart(current_customer.customer_id)
    if not validation_result['valid']:
        return jsonify(validation_result), 400
    return jsonify(validation_result), 200


@customer_order_bp.route('/orders/place', methods=['POST'])
@customer_token_required
def place_order(current_customer):
    """Place order with conditional multiple prescription upload"""
    if request.content_type and 'multipart/form-data' in request.content_type:
        shipping_data = request.form
    else:
        shipping_data = request.get_json() or {}

    prescription_files = request.files.getlist('prescription') or request.files.getlist('prescriptions')
    if not prescription_files:
        single = request.files.get('prescription') or request.files.get('prescriptions')
        if single:
            prescription_files = [single]

    order = OrderService.place_order(
        customer=current_customer,
        shipping_data=shipping_data,
        prescription_files=prescription_files
    )

    return jsonify({
        'message': 'Order placed successfully',
        'order_id': order.order_id,
        'total': float(order.total_amount),
        'status': order.status,
        'requires_prescription_review': order.requires_prescription,
        'estimated_delivery': '3-5 business days'
    }), 201


@customer_order_bp.route('/orders', methods=['GET'])
@customer_token_required
def get_orders(current_customer):
    """Get customer's order history"""
    orders = OrderService.get_customer_orders(current_customer.customer_id)
    return jsonify(orders), 200


@customer_order_bp.route('/orders/<int:order_id>', methods=['GET'])
@customer_token_required
def get_order_details(current_customer, order_id):
    """Get specific order details"""
    order_detail = OrderService.get_customer_order_details(order_id, current_customer.customer_id)
    return jsonify(order_detail), 200


@customer_order_bp.route('/orders/<int:order_id>/ocr', methods=['GET'])
@customer_token_required
def get_customer_ocr_results(current_customer, order_id):
    """Get OCR results for customer's order"""
    data = OrderService.get_ocr_results(order_id, customer_id=current_customer.customer_id)
    return jsonify(data), 200


@customer_order_bp.route('/orders/<int:order_id>/track', methods=['GET'])
@customer_token_required
def track_order(current_customer, order_id):
    """Track order status"""
    tracking_data = OrderService.get_order_tracking(order_id, current_customer.customer_id)
    return jsonify(tracking_data), 200


@customer_order_bp.route('/orders/<int:order_id>/cancel', methods=['POST'])
@customer_token_required
def cancel_order(current_customer, order_id):
    """Cancel order (only if not yet processed)"""
    OrderService.cancel_order_by_customer(order_id, current_customer.customer_id)
    return jsonify({'message': 'Order cancelled successfully'}), 200
