from flask import Blueprint, jsonify, request

from services.auth_service import AuthService


user_bp = Blueprint("user", __name__)
auth_service = AuthService()


@user_bp.post("/user/set-pin")
def set_pin():
    try:
        data = request.get_json(silent=True) or {}

        required = ["device_id", "user_id", "pin"]
        missing = [key for key in required if not data.get(key)]
        if missing:
            return jsonify({"error": f"missing required fields: {', '.join(missing)}"}), 400

        user_id = str(data["user_id"]).strip()
        device_id = str(data["device_id"]).strip()
        pin = str(data["pin"]).strip()

        if not pin.isdigit() or not 4 <= len(pin) <= 12:
            return jsonify({"error": "pin must be numeric and 4-12 digits"}), 400

        ok, message, _ = auth_service.set_pin(user_id, device_id, pin)
        if not ok:
            code = 404 if message in {"device not found", "user not found"} else 400
            return jsonify({"error": message}), code

        return jsonify({"success": True}), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
