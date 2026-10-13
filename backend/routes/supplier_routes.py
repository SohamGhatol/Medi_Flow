from flask import Blueprint, request
from models import db
from models.supplier import Supplier
from auth.decorators import token_required, role_required
from constants import Role
from utils.responses import ok, created
from utils.validation import get_json_body
from errors import NotFoundError, ValidationError

supplier_bp = Blueprint("suppliers", __name__, url_prefix="/api/suppliers")


@supplier_bp.route("", methods=["GET"])
@token_required
def list_suppliers(current_user):
    """List all active or all suppliers"""
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"
    query = Supplier.query
    if not include_inactive:
        query = query.filter(Supplier.is_active == True)
    suppliers = query.order_by(Supplier.name.asc()).all()
    return ok([s.to_dict() for s in suppliers])


@supplier_bp.route("/<int:supplier_id>", methods=["GET"])
@token_required
def get_supplier(current_user, supplier_id):
    """Get single supplier by ID"""
    supplier = Supplier.query.get(supplier_id)
    if not supplier:
        raise NotFoundError("Supplier not found")
    return ok(supplier.to_dict())


@supplier_bp.route("", methods=["POST"])
@token_required
@role_required(Role.ADMIN, Role.MANAGER)
def create_supplier(current_user):
    """Create a new supplier"""
    body = get_json_body(required=("name",))
    supplier = Supplier(
        name=body["name"].strip(),
        contact=body.get("contact"),
        email=body.get("email"),
        address=body.get("address"),
        lead_time_days=int(body.get("lead_time_days", 5)),
        is_active=bool(body.get("is_active", True))
    )
    db.session.add(supplier)
    db.session.commit()
    return created(supplier.to_dict())


@supplier_bp.route("/<int:supplier_id>", methods=["PUT"])
@token_required
@role_required(Role.ADMIN, Role.MANAGER)
def update_supplier(current_user, supplier_id):
    """Update existing supplier"""
    supplier = Supplier.query.get(supplier_id)
    if not supplier:
        raise NotFoundError("Supplier not found")
    body = get_json_body()
    if "name" in body:
        supplier.name = body["name"].strip()
    if "contact" in body:
        supplier.contact = body["contact"]
    if "email" in body:
        supplier.email = body["email"]
    if "address" in body:
        supplier.address = body["address"]
    if "lead_time_days" in body:
        supplier.lead_time_days = int(body["lead_time_days"])
    if "is_active" in body:
        supplier.is_active = bool(body["is_active"])
    db.session.commit()
    return ok(supplier.to_dict())


@supplier_bp.route("/<int:supplier_id>", methods=["DELETE"])
@token_required
@role_required(Role.ADMIN)
def delete_supplier(current_user, supplier_id):
    """Soft delete supplier by marking inactive"""
    supplier = Supplier.query.get(supplier_id)
    if not supplier:
        raise NotFoundError("Supplier not found")
    supplier.is_active = False
    db.session.commit()
    return ok({"message": f"Supplier {supplier.name} deactivated"})
