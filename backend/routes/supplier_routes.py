from flask import Blueprint, request
from auth.decorators import token_required, role_required
from constants import Role
from utils.responses import ok, created, no_content
from utils.validation import get_json_body
from services.supplier_service import SupplierService

supplier_bp = Blueprint("suppliers", __name__, url_prefix="/api/suppliers")


@supplier_bp.route("", methods=["GET"])
@token_required
def list_suppliers(current_user):
    """List all active or all suppliers"""
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"
    suppliers = SupplierService.list_suppliers(include_inactive=include_inactive)
    return ok(suppliers)


@supplier_bp.route("/<int:supplier_id>", methods=["GET"])
@token_required
def get_supplier(current_user, supplier_id):
    """Get single supplier by ID"""
    supplier = SupplierService.get_supplier(supplier_id)
    return ok(supplier)


@supplier_bp.route("", methods=["POST"])
@token_required
@role_required(Role.ADMIN, Role.MANAGER)
def create_supplier(current_user):
    """Create a new supplier"""
    body = get_json_body(required=("name",))
    supplier = SupplierService.create_supplier(body)
    return created(supplier.to_dict())


@supplier_bp.route("/<int:supplier_id>", methods=["PUT"])
@token_required
@role_required(Role.ADMIN, Role.MANAGER)
def update_supplier(current_user, supplier_id):
    """Update existing supplier"""
    body = get_json_body()
    supplier = SupplierService.update_supplier(supplier_id, body)
    return ok(supplier.to_dict())


@supplier_bp.route("/<int:supplier_id>", methods=["DELETE"])
@token_required
@role_required(Role.ADMIN)
def delete_supplier(current_user, supplier_id):
    """Soft delete supplier"""
    SupplierService.delete_supplier(supplier_id)
    return no_content()
