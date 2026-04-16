from flask import Blueprint, request
import re

from services.auth_service import AuthService
from utils.response_utils import error_response


auth_bp = Blueprint("auth", __name__)
auth_service = AuthService()
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.post("/auth/register")
def register_user():
    data = request.get_json(silent=True) or {}

    required = ["name", "email", "password"]
    missing = [key for key in required if not data.get(key)]
    if missing:
        return error_response(f"missing required fields: {', '.join(missing)}", 400)

    name = str(data["name"]).strip()
    email = str(data["email"]).strip().lower()
    password = str(data["password"]).strip()

    if len(name) < 2 or len(name) > 100:
        return error_response("name must be between 2 and 100 characters", 400)
    if not EMAIL_RE.match(email):
        return error_response("invalid email format", 400)
    if len(password) < 8:
        return error_response("password must be at least 8 characters", 400)

    payload, message = auth_service.register_user(name, email, password)
    if payload is None:
        return error_response(message, 409)
    return {
        "user_id": payload["user_id"],
        "message": message,
    }, 201


@auth_bp.post("/auth/login")
def login_user():
    data = request.get_json(silent=True) or {}

    required = ["email", "password"]
    missing = [key for key in required if not data.get(key)]
    if missing:
        return error_response(f"missing required fields: {', '.join(missing)}", 400)

    email = str(data["email"]).strip().lower()
    password = str(data["password"]).strip()

    payload, message = auth_service.login_user(email, password)
    if payload is None:
        return error_response(message, 401)

    return {
        "user_id": payload["user_id"],
        "devices": payload["devices"],
        "message": message,
    }, 200
