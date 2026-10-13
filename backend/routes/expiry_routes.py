from flask import Blueprint, jsonify
from auth.decorators import token_required, role_required
from constants import Role
from services.inventory_service import InventoryService

expiry_bp = Blueprint('expiry', __name__)


@expiry_bp.route('/alerts', methods=['GET'])
@token_required
def get_expiry_alerts(current_user):
    """Get batch expiry intelligence and alerts"""
    data = InventoryService.get_expiry_alerts()
    return jsonify(data), 200


@expiry_bp.route('/reconciliation', methods=['GET'])
@token_required
@role_required(Role.ADMIN)
def get_reconciliation(current_user):
    """Get stock discrepancy reconciliation"""
    data = InventoryService.get_reconciliation()
    return jsonify(data), 200


@expiry_bp.route('/reconciliation/sync', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def sync_reconciliation(current_user):
    """Sync and repair stock discrepancies across active batches"""
    data = InventoryService.reconcile_and_fix()
    return jsonify(data), 200
