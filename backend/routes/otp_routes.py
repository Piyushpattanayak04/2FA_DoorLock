from flask import Blueprint, jsonify, request

from services.auth_service import AuthService


otp_bp = Blueprint("otp", __name__)
auth_service = AuthService()


@otp_bp.post("/otp/generate")
def generate_otp():
    try:
        data = request.get_json(silent=True) or {}
        user_id = str(data.get("user_id", "")).strip()
        device_id = str(data.get("device_id", "")).strip()
        missing = [key for key in ["user_id", "device_id"] if not data.get(key)]
        if missing:
            return jsonify({"error": f"missing required fields: {', '.join(missing)}"}), 400

        payload, message = auth_service.generate_otp_setup(user_id, device_id)
        if payload is None:
            code = 404 if message in {"user not found", "device not found"} else 400
            return jsonify({"error": message}), code

        return jsonify({"qr_url": payload["qr_url"], "secret": payload["secret"]}), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@otp_bp.post("/otp/verify-setup")
def verify_otp_setup():
    try:
        data = request.get_json(silent=True) or {}

        required = ["user_id", "device_id", "otp"]
        missing = [key for key in required if not data.get(key)]
        if missing:
            return jsonify({"error": f"missing required fields: {', '.join(missing)}"}), 400

        user_id = str(data["user_id"]).strip()
        device_id = str(data["device_id"]).strip()
        otp = str(data["otp"]).strip()

        if not otp.isdigit() or len(otp) != 6:
            return jsonify({"error": "invalid otp format"}), 400

        ok, message = auth_service.verify_otp_setup(user_id, device_id, otp)
        if not ok:
            if message == "Invalid OTP":
                return jsonify({"error": "Invalid OTP"}), 400

            code = 404 if message in {"user not found", "device not found"} else 400
            return jsonify({"error": message}), code

        return jsonify({"success": True}), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
