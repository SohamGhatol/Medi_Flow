from flask import Blueprint, request
from services.auth_service import AuthService
from services.admin_service import AdminService
from auth.decorators import token_required, role_required
from extensions import limiter
from utils.responses import ok, created

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['POST'])
@limiter.limit("5 per minute")
def login():
    """User login endpoint"""
    data = request.get_json(silent=True) or {}
    res = AuthService.authenticate_staff(data.get('username'), data.get('password'))
    return ok(res)


@auth_bp.route('/register', methods=['POST'])
@token_required
@role_required('Admin')
def register(current_user):
    """User registration endpoint (admin only)"""
    _ = current_user
    data = request.get_json(silent=True) or {}
    res = AdminService.create_user(data)
    return created(res)


@auth_bp.route('/profile', methods=['GET'])
@token_required
def profile(current_user):
    """Get user profile"""
    return ok({
        'user_id': current_user.user_id,
        'username': current_user.username,
        'role': current_user.role.role_name if current_user.role else 'Staff',
        'created_at': current_user.created_at.isoformat() if current_user.created_at else None
    })