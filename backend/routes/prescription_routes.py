import os
from flask import Blueprint, current_app, send_from_directory, make_response
from errors import NotFoundError, PermissionDeniedError, AuthenticationError
from auth.jwt_utils import bearer_token_from_request, decode_token
from models.order import Order

prescription_bp = Blueprint("prescriptions", __name__, url_prefix="/api/prescriptions")


def _resolve_actor():
    """Return ('staff', claims) or ('customer', claims); raise AuthenticationError if neither token is valid."""
    token = bearer_token_from_request()
    if not token:
        raise AuthenticationError("Authorization token required")

    for kind, key_name in (("staff", "STAFF_JWT_SECRET_KEY"), ("customer", "CUSTOMER_JWT_SECRET_KEY")):
        try:
            return kind, decode_token(token, key_name)
        except AuthenticationError:
            continue
    raise AuthenticationError("Invalid or expired token")


@prescription_bp.route("/<int:order_id>/pages/<int:page_index>", methods=["GET"])
def get_page(order_id: int, page_index: int):
    kind, claims = _resolve_actor()
    order = Order.query.get(order_id)
    if not order:
        raise NotFoundError("Order not found")

    if kind == "customer":
        customer_id = claims.get("customer_id")
        if customer_id != order.customer_id:
            raise PermissionDeniedError("Not your prescription")

    paths = order.prescription_file_paths
    if not paths or page_index < 0 or page_index >= len(paths):
        raise NotFoundError("Prescription page not found")

    target_path = paths[page_index]
    filename = os.path.basename(target_path)

    # Determine directory
    upload_root = current_app.config.get("UPLOAD_ROOT", "uploads")
    if os.path.isabs(target_path):
        target_dir = os.path.dirname(target_path)
    else:
        candidate_dir = os.path.join(upload_root, "prescriptions")
        if not os.path.exists(os.path.join(candidate_dir, filename)):
            candidate_dir = os.path.dirname(target_path) or candidate_dir
        target_dir = candidate_dir

    if not os.path.isabs(target_dir):
        base_dir = os.path.dirname(os.path.dirname(__file__))
        target_dir = os.path.join(base_dir, target_dir)

    if not os.path.exists(os.path.join(target_dir, filename)):
        raise NotFoundError("Prescription file not found on disk")

    resp = make_response(send_from_directory(target_dir, filename, as_attachment=False))
    resp.headers["Cache-Control"] = "private, no-store, must-revalidate"
    return resp
