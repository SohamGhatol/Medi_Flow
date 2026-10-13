from datetime import datetime, timezone
import jwt
from flask import current_app, request
from errors import AuthenticationError


def encode_token(payload: dict, secret_key_name: str) -> str:
    claims = {**payload, "exp": datetime.now(timezone.utc) + current_app.config["JWT_EXPIRY"]}
    return jwt.encode(claims, current_app.config[secret_key_name], algorithm="HS256")


def decode_token(token: str, secret_key_name: str) -> dict:
    try:
        return jwt.decode(token, current_app.config[secret_key_name], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise AuthenticationError("Token has expired")
    except jwt.InvalidTokenError:
        raise AuthenticationError("Invalid token")


def bearer_token_from_request() -> str:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise AuthenticationError("Missing or malformed Authorization header")
    return header.split(" ", 1)[1]


def generate_staff_token(payload: dict) -> str:
    return encode_token(payload, "STAFF_JWT_SECRET_KEY")


def generate_customer_token(payload: dict) -> str:
    return encode_token(payload, "CUSTOMER_JWT_SECRET_KEY")


def decode_staff_token(token: str) -> dict:
    return decode_token(token, "STAFF_JWT_SECRET_KEY")


def decode_customer_token(token: str) -> dict:
    return decode_token(token, "CUSTOMER_JWT_SECRET_KEY")

