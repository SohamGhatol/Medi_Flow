from functools import wraps
from errors import AuthenticationError, PermissionDeniedError
from auth.jwt_utils import bearer_token_from_request, decode_token
from models.user import User
from models.customer import Customer


def token_required(fn):
    """Staff JWT authentication decorator. Injects current_user as first arg."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        claims = decode_token(bearer_token_from_request(), "STAFF_JWT_SECRET_KEY")
        user = User.query.get(claims.get("user_id"))
        if not user:
            raise AuthenticationError("User no longer exists")
        return fn(user, *args, **kwargs)
    return wrapper


def role_required(*roles):
    """Staff role authorization decorator."""
    allowed = set()
    for r in roles:
        if isinstance(r, (list, tuple, set)):
            allowed.update(r)
        else:
            allowed.add(r)

    def decorator(fn):
        @wraps(fn)
        def wrapper(current_user, *args, **kwargs):
            role_name = getattr(getattr(current_user, "role", None), "role_name", getattr(current_user, "role", None))
            if role_name not in allowed:
                raise PermissionDeniedError("Insufficient role")
            return fn(current_user, *args, **kwargs)
        return wrapper
    return decorator


def customer_token_required(fn):
    """Customer JWT authentication decorator. Injects current_customer as first arg."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        claims = decode_token(bearer_token_from_request(), "CUSTOMER_JWT_SECRET_KEY")
        customer = Customer.query.get(claims.get("customer_id"))
        if not customer or not customer.is_active:
            raise AuthenticationError("Customer account unavailable")
        return fn(customer, *args, **kwargs)
    return wrapper
