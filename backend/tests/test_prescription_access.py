import os
import json
from models import db
from models.order import Order
from models.customer import Customer
from models.user import User, Role
from auth.jwt_utils import generate_customer_token, generate_staff_token


def test_prescription_endpoint_security(client, app):
    # Setup roles and staff user
    role_admin = Role(role_name="Admin")
    role_staff = Role(role_name="Staff")
    db.session.add_all([role_admin, role_staff])
    db.session.commit()

    staff_user = User(username="pharmacist_bob", role_id=role_staff.role_id)
    staff_user.set_password("StaffPass123!")
    db.session.add(staff_user)

    # Setup customers
    cust_a = Customer(name="Customer A", email="cust_a@test.com", phone="9111111111")
    cust_a.set_password("CustA123!")
    cust_b = Customer(name="Customer B", email="cust_b@test.com", phone="9222222222")
    cust_b.set_password("CustB123!")
    db.session.add_all([cust_a, cust_b])
    db.session.commit()

    # Generate JWTs
    token_cust_a = generate_customer_token({"customer_id": cust_a.customer_id, "email": cust_a.email})
    token_cust_b = generate_customer_token({"customer_id": cust_b.customer_id, "email": cust_b.email})
    token_staff = generate_staff_token({"user_id": staff_user.user_id, "username": staff_user.username, "role": "Staff"})

    # Create dummy prescription file
    os.makedirs("uploads/prescriptions", exist_ok=True)
    dummy_file = "uploads/prescriptions/dummy_rx_sec_test.pdf"
    with open(dummy_file, "wb") as f:
        f.write(b"%PDF-1.4 simulated prescription pdf")

    order_a = Order(
        customer_id=cust_a.customer_id,
        total_amount=100.0,
        shipping_address="123 Hospital St",
        prescription_uploaded=True,
        prescription_file_path=json.dumps([dummy_file])
    )
    db.session.add(order_a)
    db.session.commit()

    rx_url = f"/api/prescriptions/{order_a.order_id}/pages/0"

    # 1. Unauthenticated request -> 401
    resp_unauth = client.get(rx_url)
    assert resp_unauth.status_code == 401
    resp_unauth.close()

    # 2. Customer B requesting Customer A's prescription -> 403
    resp_forbidden = client.get(rx_url, headers={"Authorization": f"Bearer {token_cust_b}"})
    assert resp_forbidden.status_code == 403
    resp_forbidden.close()

    # 3. Customer A requesting their own prescription -> 200 + private Cache-Control
    resp_cust_a = client.get(rx_url, headers={"Authorization": f"Bearer {token_cust_a}"})
    assert resp_cust_a.status_code == 200
    assert "private" in resp_cust_a.headers.get("Cache-Control", "")
    assert resp_cust_a.data == b"%PDF-1.4 simulated prescription pdf"
    resp_cust_a.close()

    # 4. Staff requesting prescription -> 200 + private Cache-Control
    resp_staff = client.get(rx_url, headers={"Authorization": f"Bearer {token_staff}"})
    assert resp_staff.status_code == 200
    assert "private" in resp_staff.headers.get("Cache-Control", "")
    assert resp_staff.data == b"%PDF-1.4 simulated prescription pdf"
    resp_staff.close()

    # 5. Invalid page index -> 404
    resp_invalid_page = client.get(f"/api/prescriptions/{order_a.order_id}/pages/99", headers={"Authorization": f"Bearer {token_staff}"})
    assert resp_invalid_page.status_code == 404
    resp_invalid_page.close()

    # Cleanup file
    if os.path.exists(dummy_file):
        try:
            os.remove(dummy_file)
        except Exception:
            pass
