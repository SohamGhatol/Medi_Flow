from flask import Blueprint, request
from services.admin_service import AdminService
from auth.decorators import token_required, role_required
from utils.responses import ok, created

admin_bp = Blueprint('admin', __name__)

# User Management

@admin_bp.route('/users', methods=['GET'])
@token_required
@role_required('Admin')
def get_users(current_user):
    """Get all users (Admin only)"""
    return ok(AdminService.get_users())


@admin_bp.route('/users/<int:id>', methods=['GET'])
@token_required
@role_required('Admin')
def get_user(current_user, id):
    """Get a specific user by ID (Admin only)"""
    return ok(AdminService.get_user(id))


@admin_bp.route('/users', methods=['POST'])
@token_required
@role_required('Admin')
def create_user(current_user):
    """Create a new user (Admin only)"""
    data = request.get_json() or {}
    res = AdminService.create_user(data)
    return created(res)


@admin_bp.route('/users/<int:id>', methods=['PUT'])
@token_required
@role_required('Admin')
def update_user(current_user, id):
    """Update a user (Admin only)"""
    data = request.get_json() or {}
    res = AdminService.update_user(id, data)
    return ok(res)


@admin_bp.route('/users/<int:id>', methods=['DELETE'])
@token_required
@role_required('Admin')
def delete_user(current_user, id):
    """Delete a user (Admin only)"""
    res = AdminService.delete_user(id)
    return ok(res)


# Role Management

@admin_bp.route('/roles', methods=['GET'])
@token_required
@role_required('Admin')
def get_roles(current_user):
    """Get all roles (Admin only)"""
    return ok(AdminService.get_roles())


# Company Management

@admin_bp.route('/companies', methods=['GET'])
@token_required
def get_companies(current_user):
    """Get all companies"""
    return ok(AdminService.get_companies())


@admin_bp.route('/companies/<int:id>', methods=['GET'])
@token_required
def get_company(current_user, id):
    """Get a specific company by ID"""
    return ok(AdminService.get_company(id))


@admin_bp.route('/companies', methods=['POST'])
@token_required
@role_required('Admin')
def create_company(current_user):
    """Create a new company (Admin only)"""
    data = request.get_json() or {}
    res = AdminService.create_company(data)
    return created(res)


@admin_bp.route('/companies/<int:id>', methods=['PUT'])
@token_required
@role_required('Admin')
def update_company(current_user, id):
    """Update a company (Admin only)"""
    data = request.get_json() or {}
    res = AdminService.update_company(id, data)
    return ok(res)


@admin_bp.route('/companies/<int:id>', methods=['DELETE'])
@token_required
@role_required('Admin')
def delete_company(current_user, id):
    """Delete a company (Admin only)"""
    res = AdminService.delete_company(id)
    return ok(res)