from flask import Blueprint, request, jsonify
from auth.decorators import token_required, role_required
from constants import Role
from services.purchase_service import PurchaseService
from utils.validation import get_json_body

purchase_bp = Blueprint('purchases', __name__)


@purchase_bp.route('/', methods=['GET'])
@token_required
def get_purchases(current_user):
    """Get all purchases with optional filtering"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    medicine_id = request.args.get('medicine_id')

    purchases = PurchaseService.list_purchases(
        start_date=start_date,
        end_date=end_date,
        medicine_id=medicine_id
    )
    return jsonify(purchases), 200


@purchase_bp.route('/', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def create_purchase(current_user):
    """Create a new purchase (Admin only)"""
    data = request.get_json() or {}
    purchase = PurchaseService.create_purchase(data)
    return jsonify({
        'message': 'Purchase created successfully',
        'purchase_id': purchase.purchase_id,
        'total': float(purchase.total)
    }), 201


@purchase_bp.route('/<int:id>', methods=['GET'])
@token_required
def get_purchase(current_user, id):
    """Get a specific purchase by ID"""
    purchase_data = PurchaseService.get_purchase(id)
    return jsonify(purchase_data), 200


@purchase_bp.route('/<int:id>/status', methods=['PUT'])
@token_required
@role_required(Role.ADMIN, Role.MANAGER)
def update_purchase_status(current_user, id):
    """Update purchase status (e.g. mark as received) and create batches appropriately"""
    body = get_json_body(required=('status',))
    batch_info = {k: body.get(k) for k in ('batch_no', 'mfg_date', 'exp_date') if body.get(k)}
    purchase = PurchaseService.update_status(id, body['status'], batch_info)
    return jsonify({
        'message': f'Purchase marked as {purchase.status}',
        'status': purchase.status,
        'purchase': purchase.to_dict()
    }), 200