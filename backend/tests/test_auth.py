import pytest
from models import db
from models.user import User, Role
from models.customer import Customer
from auth.jwt_utils import (
    generate_staff_token,
    generate_customer_token,
    decode_staff_token,
    decode_customer_token,
)
from services.auth_service import AuthService


def test_auth_token_segregation(app):
    staff_token = generate_staff_token({"user_id": 1, "username": "admin", "role": "Admin"})
    cust_token = generate_customer_token({"customer_id": 42, "email": "test@example.com", "name": "Test"})

    # Staff token decoded by staff decoder succeeds
    staff_payload = decode_staff_token(staff_token)
    assert staff_payload["username"] == "admin"

    # Staff token decoded by customer decoder fails
    with pytest.raises(Exception):
        decode_customer_token(staff_token)

    # Customer token decoded by customer decoder succeeds
    cust_payload = decode_customer_token(cust_token)
    assert cust_payload["customer_id"] == 42

    # Customer token decoded by staff decoder fails
    with pytest.raises(Exception):
        decode_staff_token(cust_token)


def test_auth_service_authenticate_staff(app):
    role = Role(role_name="Staff")
    db.session.add(role)
    db.session.commit()

    u = User(username="staff_john", role_id=role.role_id)
    u.set_password("SecurePass123!")
    db.session.add(u)
    db.session.commit()

    # Successful login
    auth_res = AuthService.authenticate_staff("staff_john", "SecurePass123!")
    assert auth_res["user"]["username"] == "staff_john"
    assert "token" in auth_res

    # Bad password
    with pytest.raises(Exception):
        AuthService.authenticate_staff("staff_john", "WrongPassword")


def test_auth_hardening_staff_register_and_forgot_password(client, app):
    # 1. Unauthenticated staff registration is blocked
    resp_unauth = client.post("/api/auth/register", json={
        "username": "new_staff",
        "password": "Password123!",
        "role_id": 1
    })
    assert resp_unauth.status_code == 401

    # 2. Staff user cannot register another staff (Admin only)
    role_staff = Role(role_name="Staff")
    role_admin = Role(role_name="Admin")
    db.session.add_all([role_staff, role_admin])
    db.session.commit()

    staff_user = User(username="clerk", role_id=role_staff.role_id)
    staff_user.set_password("Clerk12345!")
    admin_user = User(username="admin_super", role_id=role_admin.role_id)
    admin_user.set_password("Admin12345!")
    db.session.add_all([staff_user, admin_user])
    db.session.commit()

    staff_token = generate_staff_token({"user_id": staff_user.user_id, "username": "clerk", "role": "Staff"})
    admin_token = generate_staff_token({"user_id": admin_user.user_id, "username": "admin_super", "role": "Admin"})

    resp_forbidden = client.post(
        "/api/auth/register",
        headers={"Authorization": f"Bearer {staff_token}"},
        json={
            "username": "unauthorized_staff",
            "password": "Password123!",
            "role_id": role_staff.role_id
        }
    )
    assert resp_forbidden.status_code == 403

    # Admin user can register new staff
    resp_ok = client.post(
        "/api/auth/register",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "username": "legit_staff",
            "password": "Password123!",
            "role_id": role_staff.role_id
        }
    )
    assert resp_ok.status_code == 201

    # 3. Customer forgot-password never leaks reset token in HTTP response
    cust = Customer(name="John Doe", email="johndoe@example.com", phone="9988776655")
    cust.set_password("CustomerPass123!")
    db.session.add(cust)
    db.session.commit()

    resp_forgot = client.post("/api/customer/forgot-password", json={
        "email": "johndoe@example.com"
    })
    assert resp_forgot.status_code == 200
    resp_json = resp_forgot.get_json()
    assert "token" not in resp_json
    assert "reset_token" not in resp_json
    assert "password reset" in resp_json.get("message", "").lower() or "reset" in resp_json.get("message", "").lower()
