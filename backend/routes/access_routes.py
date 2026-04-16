from flask import Blueprint, jsonify, request

from services.auth_service import AuthService


access_bp = Blueprint("access", __name__)
auth_service = AuthService()


@access_bp.post("/access/verify")
def verify_access():
    try:
        data = request.get_json(silent=True) or {}

        required = ["device_id", "pin", "otp"]
        missing = [key for key in required if not data.get(key)]
        if missing:
            return jsonify({"error": f"missing required fields: {', '.join(missing)}"}), 400

        device_id = str(data["device_id"]).strip()
        user_id = str(data.get("user_id", "")).strip() or None
        pin = str(data["pin"]).strip()
        otp = str(data["otp"]).strip()

        if not pin.isdigit() or not 4 <= len(pin) <= 12:
            return jsonify({"access": "denied"}), 200
        if not otp.isdigit() or len(otp) != 6:
            return jsonify({"access": "denied"}), 200

        ok, _ = auth_service.verify_access(device_id, user_id, pin, otp)
        if ok:
            return jsonify({"access": "granted"}), 200

        return jsonify({"access": "denied"}), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
