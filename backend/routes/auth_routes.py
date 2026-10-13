from flask import Blueprint, request, jsonify
from models.user import User, db
from auth.decorators import token_required, role_required
from auth.jwt_utils import encode_token
from errors import ValidationError, AuthenticationError, ConflictError

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['POST'])
def login():
    """User login endpoint"""
    data = request.get_json(silent=True)
    
    if not data or not data.get('username') or not data.get('password'):
        raise ValidationError('Username and password required!')
    
    user = User.query.filter_by(username=data['username']).first()
    
    if not user or not user.check_password(data['password']):
        raise AuthenticationError('Invalid credentials!')
    
    # Generate token using unified JWT utility
    token = encode_token({
        'user_id': user.user_id,
        'username': user.username,
        'role': user.role.role_name
    }, 'STAFF_JWT_SECRET_KEY')
    
    return jsonify({
        'token': token,
        'user': {
            'user_id': user.user_id,
            'username': user.username,
            'role': user.role.role_name
        }
    }), 200


@auth_bp.route('/register', methods=['POST'])
def register():
    """User registration endpoint (admin only)"""
    data = request.get_json(silent=True)
    
    if not data or not data.get('username') or not data.get('password') or not data.get('role_id'):
        raise ValidationError('Username, password, and role_id required!')
    
    # Check if user already exists
    if User.query.filter_by(username=data['username']).first():
        raise ConflictError('Username already exists!')
    
    # Create new user
    new_user = User(
        username=data['username'],
        role_id=data['role_id']
    )
    new_user.set_password(data['password'])
    
    db.session.add(new_user)
    db.session.commit()
    
    return jsonify({'message': 'User created successfully!'}), 201


@auth_bp.route('/profile', methods=['GET'])
@token_required
def profile(current_user):
    """Get user profile"""
    return jsonify({
        'user_id': current_user.user_id,
        'username': current_user.username,
        'role': current_user.role.role_name,
        'created_at': current_user.created_at.isoformat() if hasattr(current_user.created_at, 'isoformat') else str(current_user.created_at)
    }), 200