import re

from auth.jwt_utils import decode_token, encode_token
from errors import AuthenticationError, ConflictError, NotFoundError, ValidationError
from models import db
from models.customer import Customer


class CustomerService:
    @staticmethod
    def register(data: dict) -> Customer:
        required_fields = ['name', 'email', 'phone', 'password', 'address']
        for field in required_fields:
            if field not in data or not str(data[field]).strip():
                raise ValidationError(f"Missing required field: {field}")

        name = data['name'].strip()
        email = data['email'].strip().lower()
        phone = data['phone'].strip()
        password = data['password']
        address = data['address'].strip()
        pincode = str(data.get('pincode', '')).strip() if data.get('pincode') else None

        if len(name) < 2 or len(name) > 100:
            raise ValidationError("Name must be between 2 and 100 characters")

        if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email):
            raise ValidationError("Invalid email format")

        if not re.match(r'^[6-9]\d{9}$', phone) and not re.match(r'^\d{10}$', phone):
            raise ValidationError("Please enter a valid 10-digit mobile number")

        if pincode and not re.match(r'^\d{6}$', pincode):
            raise ValidationError("Please enter a valid 6-digit pincode")

        if (len(password) < 8 or
            not re.search(r'[A-Z]', password) or
            not re.search(r'[a-z]', password) or
            not re.search(r'\d', password) or
            not re.search(r'[^A-Za-z0-9]', password)):
            raise ValidationError("Password must be at least 8 characters and contain uppercase, lowercase, number, and special character")

        if Customer.query.filter_by(email=email).first():
            raise ConflictError("An account with this email already exists. Please sign in instead.")

        new_customer = Customer(
            name=name,
            email=email,
            phone=phone,
            address=address,
            city=str(data.get('city', '')).strip() if data.get('city') else None,
            state=str(data.get('state', '')).strip() if data.get('state') else None,
            pincode=pincode
        )
        new_customer.set_password(password)

        db.session.add(new_customer)
        db.session.commit()
        return new_customer

    @staticmethod
    def login(email: str, password: str) -> tuple[str, Customer]:
        email = str(email or '').strip().lower()
        if not email or not password:
            raise AuthenticationError("Invalid email or password")

        customer = Customer.query.filter_by(email=email).first()
        if not customer or not customer.check_password(password):
            raise AuthenticationError("Invalid email or password")

        if not customer.is_active:
            raise AuthenticationError("Your account is currently unavailable. Please contact support.")

        token = encode_token({
            'customer_id': customer.customer_id,
            'email': customer.email
        }, 'CUSTOMER_JWT_SECRET_KEY')

        return token, customer

    @staticmethod
    def update_profile(customer: Customer, data: dict) -> Customer:
        if 'name' in data:
            customer.name = str(data['name']).strip()
        if 'phone' in data:
            customer.phone = str(data['phone']).strip()
        if 'address' in data:
            customer.address = str(data['address']).strip()
        if 'city' in data:
            customer.city = str(data['city']).strip()
        if 'state' in data:
            customer.state = str(data['state']).strip()
        if 'pincode' in data:
            customer.pincode = str(data['pincode']).strip()

        db.session.commit()
        return customer

    @staticmethod
    def change_password(customer: Customer, current_password: str, new_password: str) -> None:
        if not current_password or not new_password:
            raise ValidationError("Current and new password required")

        if not customer.check_password(current_password):
            raise AuthenticationError("Current password is incorrect")

        customer.set_password(new_password)
        db.session.commit()

    @staticmethod
    def generate_reset_token(email: str) -> str | None:
        email = str(email or '').strip().lower()
        if not email:
            raise ValidationError("Email required")

        customer = Customer.query.filter_by(email=email).first()
        if not customer:
            return None

        return encode_token({
            'customer_id': customer.customer_id,
            'purpose': 'password_reset'
        }, 'CUSTOMER_JWT_SECRET_KEY')

    @staticmethod
    def reset_password(reset_token: str, new_password: str) -> None:
        if not reset_token or not new_password:
            raise ValidationError("Reset token and new password required")

        token_data = decode_token(reset_token, 'CUSTOMER_JWT_SECRET_KEY')
        if token_data.get('purpose') != 'password_reset':
            raise AuthenticationError("Invalid reset token")

        customer = Customer.query.get(token_data.get('customer_id'))
        if not customer:
            raise NotFoundError("Customer not found")

        customer.set_password(new_password)
        db.session.commit()
