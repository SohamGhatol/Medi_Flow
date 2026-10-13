from flask import Blueprint, request, jsonify
from auth.decorators import customer_token_required
from services.cart_service import CartService
from errors import ValidationError

customer_cart_bp = Blueprint('customer_cart', __name__)


@customer_cart_bp.route('/cart', methods=['GET'])
@customer_token_required
def get_cart(current_customer):
    """Get customer's shopping cart"""
    cart_data = CartService.get_cart(current_customer.customer_id)
    return jsonify(cart_data), 200


@customer_cart_bp.route('/cart/add', methods=['POST'])
@customer_token_required
def add_to_cart(current_customer):
    """Add item to cart"""
    data = request.get_json() or {}
    medicine_id = data.get('medicine_id')
    quantity = data.get('quantity')
    if not medicine_id or quantity is None:
        raise ValidationError('Medicine ID and quantity required')

    cart_item_id, is_new = CartService.add_to_cart(
        customer_id=current_customer.customer_id,
        medicine_id=int(medicine_id),
        quantity=int(quantity)
    )

    if is_new:
        return jsonify({'message': 'Item added to cart', 'cart_item_id': cart_item_id}), 201
    return jsonify({'message': 'Cart updated successfully', 'cart_item_id': cart_item_id}), 200


@customer_cart_bp.route('/cart/update/<int:cart_item_id>', methods=['PUT'])
@customer_token_required
def update_cart_item(current_customer, cart_item_id):
    """Update cart item quantity"""
    data = request.get_json() or {}
    if 'quantity' not in data:
        raise ValidationError('Quantity required')

    new_qty = CartService.update_cart_item(
        customer_id=current_customer.customer_id,
        cart_item_id=cart_item_id,
        quantity=int(data['quantity'])
    )
    return jsonify({'message': 'Cart updated successfully', 'quantity': new_qty}), 200


@customer_cart_bp.route('/cart/remove/<int:cart_item_id>', methods=['DELETE'])
@customer_token_required
def remove_from_cart(current_customer, cart_item_id):
    """Remove item from cart"""
    CartService.remove_from_cart(current_customer.customer_id, cart_item_id)
    return jsonify({'message': 'Item removed from cart'}), 200


@customer_cart_bp.route('/cart/clear', methods=['DELETE'])
@customer_token_required
def clear_cart(current_customer):
    """Clear entire cart"""
    CartService.clear_cart(current_customer.customer_id)
    return jsonify({'message': 'Cart cleared successfully'}), 200


@customer_cart_bp.route('/cart/count', methods=['GET'])
@customer_token_required
def get_cart_count(current_customer):
    """Get number of items in cart"""
    count = CartService.get_cart_count(current_customer.customer_id)
    return jsonify({'count': count}), 200
