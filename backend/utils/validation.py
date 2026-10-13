from flask import request
from errors import ValidationError


def get_json_body(required: tuple[str, ...] = ()) -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ValidationError("Request body must be valid JSON")
    missing = [f for f in required if body.get(f) in (None, "")]
    if missing:
        raise ValidationError("Missing required fields", details={"fields": missing})
    return body


def positive_int(value, field: str) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be an integer")
    if n <= 0:
        raise ValidationError(f"{field} must be greater than 0")
    return n
