from flask import Blueprint, request, jsonify
from auth.decorators import token_required, role_required
from constants import Role
from services.replenishment_service import ReplenishmentService
from utils.validation import get_json_body
from utils.responses import ok, created

replenishment_bp = Blueprint('replenishment', __name__)


@replenishment_bp.route('', methods=['GET'])
@token_required
def get_replenishment_predictions(current_user):
    """Calculate and return smart replenishment predictions"""
    predictions = ReplenishmentService.calculate_predictions()
    return jsonify(predictions), 200


@replenishment_bp.route('/orders', methods=['POST'])
@token_required
@role_required(Role.ADMIN, Role.MANAGER)
def create_orders(current_user):
    """Create purchase orders directly from replenishment suggestions"""
    body = get_json_body(required=("suggestions",))
    purchases = ReplenishmentService.create_purchase_orders(body["suggestions"])
    return created([p.to_dict() for p in purchases])
