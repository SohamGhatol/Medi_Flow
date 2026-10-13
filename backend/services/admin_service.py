from models.user import User, Role, db
from models.medicine import Company
from errors import NotFoundError, ValidationError, ConflictError


class AdminService:
    @staticmethod
    def get_users():
        users = User.query.all()
        return [
            {
                'user_id': u.user_id,
                'username': u.username,
                'role': u.role.role_name if u.role else None,
                'created_at': u.created_at.isoformat() if u.created_at else None,
            }
            for u in users
        ]

    @staticmethod
    def get_user(user_id):
        user = User.query.get(user_id)
        if not user:
            raise NotFoundError("User not found")
        return {
            'user_id': user.user_id,
            'username': user.username,
            'role_id': user.role_id,
            'role': user.role.role_name if user.role else None,
            'created_at': user.created_at.isoformat() if user.created_at else None,
        }

    @staticmethod
    def create_user(data):
        for field in ['username', 'password', 'role_id']:
            if not data.get(field):
                raise ValidationError(f"Missing required field: {field}")

        if User.query.filter_by(username=data['username']).first():
            raise ConflictError("Username already exists")

        role = Role.query.get(data['role_id'])
        if not role:
            raise NotFoundError("Role not found")

        user = User(
            username=data['username'],
            role_id=data['role_id']
        )
        user.set_password(data['password'])

        try:
            db.session.add(user)
            db.session.commit()
            return {
                'message': 'User created successfully',
                'user_id': user.user_id
            }
        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def update_user(user_id, data):
        user = User.query.get(user_id)
        if not user:
            raise NotFoundError("User not found")

        if 'username' in data and data['username'] != user.username:
            if User.query.filter_by(username=data['username']).first():
                raise ConflictError("Username already exists")
            user.username = data['username']

        if 'password' in data and data['password']:
            user.set_password(data['password'])

        if 'role_id' in data:
            role = Role.query.get(data['role_id'])
            if not role:
                raise NotFoundError("Role not found")
            user.role_id = data['role_id']

        try:
            db.session.commit()
            return {'message': 'User updated successfully'}
        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def delete_user(user_id):
        user = User.query.get(user_id)
        if not user:
            raise NotFoundError("User not found")

        try:
            db.session.delete(user)
            db.session.commit()
            return {'message': 'User deleted successfully'}
        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def get_roles():
        roles = Role.query.all()
        return [{'role_id': r.role_id, 'role_name': r.role_name} for r in roles]

    @staticmethod
    def get_companies():
        companies = Company.query.all()
        return [
            {
                'company_id': c.company_id,
                'name': c.name,
                'contact': c.contact,
                'address': c.address,
            }
            for c in companies
        ]

    @staticmethod
    def get_company(company_id):
        company = Company.query.get(company_id)
        if not company:
            raise NotFoundError("Company not found")
        return {
            'company_id': company.company_id,
            'name': company.name,
            'contact': company.contact,
            'address': company.address,
        }

    @staticmethod
    def create_company(data):
        if not data.get('name'):
            raise ValidationError("Missing required field: name")

        company = Company(
            name=data['name'],
            contact=data.get('contact', ''),
            address=data.get('address', '')
        )
        try:
            db.session.add(company)
            db.session.commit()
            return {
                'message': 'Company created successfully',
                'company_id': company.company_id
            }
        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def update_company(company_id, data):
        company = Company.query.get(company_id)
        if not company:
            raise NotFoundError("Company not found")

        if 'name' in data:
            company.name = data['name']
        if 'contact' in data:
            company.contact = data['contact']
        if 'address' in data:
            company.address = data['address']

        try:
            db.session.commit()
            return {'message': 'Company updated successfully'}
        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def delete_company(company_id):
        company = Company.query.get(company_id)
        if not company:
            raise NotFoundError("Company not found")

        try:
            db.session.delete(company)
            db.session.commit()
            return {'message': 'Company deleted successfully'}
        except Exception:
            db.session.rollback()
            raise
