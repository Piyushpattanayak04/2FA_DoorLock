from flask import jsonify



def api_response(status: str, access: str, message: str = "", code: int = 200):
    body = {
        "status": status,
        "access": access,
        "message": message,
    }
    return jsonify(body), code



def error_response(message: str, code: int = 400):
    return jsonify({"status": "fail", "message": message}), code


def success_response(message: str, data: dict | list | None = None, code: int = 200):
    payload = {"status": "success", "message": message}
    if data is not None:
        payload["data"] = data
    return jsonify(payload), code
