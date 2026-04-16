from flask import Blueprint, jsonify, request

from services.auth_service import AuthService
from services.device_service import DeviceService


device_bp = Blueprint("device", __name__)
device_service = DeviceService()
auth_service = AuthService()


@device_bp.post("/device/register")
def register_device():
    try:
        data = request.get_json(silent=True) or {}

        required = ["device_id", "device_name"]
        missing = [key for key in required if not data.get(key)]
        if missing:
            return jsonify({"error": f"missing required fields: {', '.join(missing)}"}), 400

        device_id = str(data["device_id"]).strip()
        device_name = str(data["device_name"]).strip()

        if not device_id or len(device_id) > 64:
            return jsonify({"error": "invalid device_id"}), 400
        if not device_name or len(device_name) > 128:
            return jsonify({"error": "invalid device_name"}), 400

        payload, _ = device_service.register_device(device_id, device_name)
        return jsonify(payload), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@device_bp.post("/device/link")
def link_device():
    try:
        data = request.get_json(silent=True) or {}

        required = ["user_id", "device_id"]
        missing = [key for key in required if not data.get(key)]
        if missing:
            return jsonify({"error": f"missing required fields: {', '.join(missing)}"}), 400

        user_id = str(data["user_id"]).strip()
        device_id = str(data["device_id"]).strip()

        ok, message = device_service.link_device(user_id, device_id)
        if not ok:
            if message == "Device not found":
                return jsonify({"error": "Device not found"}), 404
            return jsonify({"error": message}), 400

        return jsonify({"success": True}), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@device_bp.get("/device/setup-status")
def setup_status():
    try:
        device_id = str(request.args.get("device_id", "")).strip()
        if not device_id:
            return jsonify({"error": "missing required query parameter: device_id"}), 400

        payload, message = device_service.get_setup_status(device_id)
        if payload is None:
            return jsonify({"error": message}), 404

        return jsonify(payload), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@device_bp.post("/device/setup-status-update")
def setup_status_update():
    try:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "invalid JSON body"}), 400

        # Support both snake_case and camelCase for frontend compatibility.
        device_id = str(data.get("device_id") or data.get("deviceId") or "").strip()
        if not device_id:
            return jsonify({"error": "missing required fields: device_id"}), 400

        setup_data = data.get("setup") if isinstance(data.get("setup"), dict) else {}

        field_name = str(data.get("field", "")).strip().lower()
        raw_field_value = data.get("value") if "value" in data else None

        def get_raw_value(*keys):
            for key in keys:
                if key in data:
                    return data[key], True
                if key in setup_data:
                    return setup_data[key], True
            return None, False

        def parse_bool_field(label: str, *keys):
            raw_value, present = get_raw_value(*keys)
            if not present:
                return None, False, None

            if isinstance(raw_value, bool):
                return raw_value, True, None
            if isinstance(raw_value, int) and raw_value in {0, 1}:
                return bool(raw_value), True, None
            if isinstance(raw_value, str):
                value = raw_value.strip().lower()
                if value in {"true", "1", "yes", "on"}:
                    return True, True, None
                if value in {"false", "0", "no", "off"}:
                    return False, True, None

            return None, True, f"{label} must be a boolean"

        pin_value, has_pin, pin_error = parse_bool_field("pin_set", "pin_set", "pinSet")
        totp_value, has_totp, totp_error = parse_bool_field("totp_set", "totp_set", "totpSet")
        rfid_value, has_rfid, rfid_error = parse_bool_field("rfid_set", "rfid_set", "rfidSet")

        # Support lock payload style: {"field": "pin_set", "value": true}
        if field_name:
            if field_name not in {"pin_set", "totp_set", "rfid_set"}:
                return jsonify({"error": "field must be one of pin_set, totp_set, rfid_set"}), 400

            field_value, _, field_error = parse_bool_field(field_name, "value")
            if field_error:
                return jsonify({"error": field_error}), 400

            if field_name == "pin_set":
                pin_value = field_value
                has_pin = True
            elif field_name == "totp_set":
                totp_value = field_value
                has_totp = True
            else:
                rfid_value = field_value
                has_rfid = True

            # Silence false-positive "unused variable" in some linters.
            _ = raw_field_value

        errors = [err for err in [pin_error, totp_error, rfid_error] if err]
        if errors:
            return jsonify({"error": "; ".join(errors)}), 400

        if not (has_pin or has_totp or has_rfid):
            return jsonify({"error": "at least one of pin_set, totp_set, rfid_set is required"}), 400

        ok, message = device_service.update_setup_status(
            device_id=device_id,
            pin_set=pin_value if has_pin else None,
            totp_set=totp_value if has_totp else None,
            rfid_set=rfid_value if has_rfid else None,
            pin=str(data.get("pin", "")).strip() if "pin" in data else None,
        )
        if not ok:
            if message == "Device not found":
                return jsonify({"error": "Device not found"}), 404
            return jsonify({"error": message}), 400

        payload, _ = device_service.get_setup_status(device_id)
        return jsonify({"success": True, "device": payload}), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@device_bp.get("/device/status")
def device_status():
    try:
        device_id = str(request.args.get("device_id", "")).strip()
        if not device_id:
            return jsonify({"error": "missing required query parameter: device_id"}), 400

        payload, message = device_service.get_status(device_id)
        if payload is None:
            return jsonify({"error": message}), 404

        return jsonify(payload), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@device_bp.post("/device/heartbeat")
def device_heartbeat():
    try:
        data = request.get_json(silent=True) or {}
        device_id = str(data.get("device_id", "")).strip()
        status = str(data.get("status", "")).strip()

        required = [key for key in ["device_id", "status"] if not data.get(key)]
        if required:
            return jsonify({"error": f"missing required fields: {', '.join(required)}"}), 400

        if not device_id:
            return jsonify({"error": "missing required fields: device_id"}), 400
        if not status:
            return jsonify({"error": "missing required fields: status"}), 400

        ok, message = device_service.heartbeat(device_id)
        if not ok:
            return jsonify({"error": message}), 404

        return jsonify({"ok": True}), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@device_bp.post("/device/set-pin")
def device_set_pin():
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
