from models.user import User
from auth.jwt_utils import encode_token
from errors import ValidationError, AuthenticationError


class AuthService:
    @staticmethod
    def authenticate_staff(username: str, password: str) -> dict:
        if not username or not password:
            raise ValidationError('Username and password required!')

        user = User.query.filter_by(username=username).first()
        if not user or not user.check_password(password):
            raise AuthenticationError('Invalid credentials!')

        token = encode_token({
            'user_id': user.user_id,
            'username': user.username,
            'role': user.role.role_name if user.role else 'Staff'
        }, 'STAFF_JWT_SECRET_KEY')

        return {
            'token': token,
            'user': {
                'user_id': user.user_id,
                'username': user.username,
                'role': user.role.role_name if user.role else 'Staff'
            }
        }
