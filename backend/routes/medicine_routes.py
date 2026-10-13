from flask import Blueprint, request, jsonify
from auth.decorators import token_required, role_required
from constants import Role
from services.medicine_service import MedicineService

medicine_bp = Blueprint('medicines', __name__)


@medicine_bp.route('/', methods=['GET'])
@token_required
def get_medicines(current_user):
    """Get all medicines with optional filtering"""
    name_filter = request.args.get('name')
    company_filter = request.args.get('company')
    expiring_soon = request.args.get('expiring_soon', False)

    medicines = MedicineService.list_medicines(
        name_filter=name_filter,
        company_filter=company_filter,
        expiring_soon=expiring_soon
    )
    return jsonify(medicines), 200


@medicine_bp.route('/<int:id>', methods=['GET'])
@token_required
def get_medicine(current_user, id):
    """Get a specific medicine by ID"""
    medicine_data = MedicineService.get_medicine(id)
    return jsonify(medicine_data), 200


@medicine_bp.route('/', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def create_medicine(current_user):
    """Create a new medicine (Admin only)"""
    data = request.get_json() or {}
    resp, code = MedicineService.create_medicine(data)
    return jsonify(resp), code


@medicine_bp.route('/<int:id>/batches', methods=['GET'])
@token_required
def get_medicine_batches(current_user, id):
    """Get all batches for a specific medicine"""
    batches = MedicineService.get_batches(id)
    return jsonify(batches), 200


@medicine_bp.route('/<int:id>/batches', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def add_stock_batch(current_user, id):
    """Add a new stock batch to an existing medicine (Admin only)"""
    data = request.get_json() or {}
    resp, code = MedicineService.add_batch(id, data)
    return jsonify(resp), code


@medicine_bp.route('/<int:id>', methods=['PUT'])
@token_required
@role_required(Role.ADMIN)
def update_medicine(current_user, id):
    """Update a medicine (Admin only)"""
    data = request.get_json() or {}
    MedicineService.update_medicine(id, data)
    return jsonify({'message': 'Medicine updated successfully'}), 200


@medicine_bp.route('/<int:id>/image', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def upload_medicine_image(current_user, id):
    """Upload a medicine image (Admin only)"""
    file = request.files.get('image')
    image_url = MedicineService.upload_image(id, file)
    return jsonify({
        'message': 'Image uploaded successfully',
        'image_url': image_url
    }), 200


@medicine_bp.route('/<int:id>', methods=['DELETE'])
@token_required
@role_required(Role.ADMIN)
def delete_medicine(current_user, id):
    """Delete a medicine (Admin only)"""
    MedicineService.delete_medicine(id)
    return jsonify({'message': 'Medicine deleted successfully'}), 200


@medicine_bp.route('/low-stock', methods=['GET'])
@token_required
def get_low_stock_medicines(current_user):
    """Get medicines with low stock"""
    medicines = MedicineService.get_low_stock_medicines()
    return jsonify(medicines), 200