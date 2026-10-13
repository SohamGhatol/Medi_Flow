from flask import Blueprint, request, jsonify
import logging
from auth.decorators import customer_token_required
from services.customer_service import CustomerService
from services.notification_service import notifier
from extensions import limiter
from utils.responses import ok, created
from errors import ValidationError

logger = logging.getLogger(__name__)
customer_auth_bp = Blueprint('customer_auth', __name__)


@customer_auth_bp.route('/register', methods=['POST'])
def register():
    """Customer registration"""
    data = request.get_json() or {}
    new_customer = CustomerService.register(data)
    return jsonify({
        'message': 'Registration successful! Please login.',
        'customer_id': new_customer.customer_id
    }), 201


@customer_auth_bp.route('/login', methods=['POST'])
@limiter.limit("5 per minute")
def login():
    """Customer login"""
    data = request.get_json() or {}
    token, customer = CustomerService.login(
        email=data.get('email'),
        password=data.get('password')
    )
    return jsonify({
        'message': 'Login successful',
        'token': token,
        'customer': {
            'customer_id': customer.customer_id,
            'name': customer.name,
            'email': customer.email,
            'phone': customer.phone,
            'address': customer.address,
            'city': customer.city,
            'state': customer.state,
            'pincode': customer.pincode
        }
    }), 200


@customer_auth_bp.route('/profile', methods=['GET'])
@customer_token_required
def get_profile(current_customer):
    """Get customer profile"""
    return jsonify({
        'customer_id': current_customer.customer_id,
        'name': current_customer.name,
        'email': current_customer.email,
        'phone': current_customer.phone,
        'address': current_customer.address,
        'city': current_customer.city,
        'state': current_customer.state,
        'pincode': current_customer.pincode,
        'created_at': current_customer.created_at.isoformat() if current_customer.created_at else None
    }), 200


@customer_auth_bp.route('/profile', methods=['PUT'])
@customer_token_required
def update_profile(current_customer):
    """Update customer profile"""
    data = request.get_json() or {}
    CustomerService.update_profile(current_customer, data)
    return jsonify({'message': 'Profile updated successfully'}), 200


@customer_auth_bp.route('/change-password', methods=['POST'])
@customer_token_required
def change_password(current_customer):
    """Change customer password"""
    data = request.get_json() or {}
    CustomerService.change_password(
        customer=current_customer,
        current_password=data.get('current_password'),
        new_password=data.get('new_password')
    )
    return jsonify({'message': 'Password changed successfully'}), 200


@customer_auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """Forgot password - send instructions without token leakage"""
    data = request.get_json() or {}
    email = data.get('email')
    reset_token = CustomerService.generate_reset_token(email)
    if reset_token:
        try:
            notifier.send_email(
                to=email,
                subject="Medi-Flow Systems - Password Reset Token",
                body=f"Your password reset token is: {reset_token}\nThis token expires in 30 minutes."
            )
        except Exception as exc:
            logger.warning("Could not send password reset notification: %s", exc)

    return jsonify({'message': 'If an account exists with this email, password reset instructions have been sent.'}), 200


@customer_auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """Reset password using token"""
    data = request.get_json() or {}
    CustomerService.reset_password(
        reset_token=data.get('reset_token'),
        new_password=data.get('new_password')
    )
    return jsonify({'message': 'Password reset successful'}), 200
