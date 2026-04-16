from flask import Blueprint, request

from services.auth_service import AuthService
from utils.response_utils import error_response


logs_bp = Blueprint("logs", __name__)
auth_service = AuthService()


@logs_bp.get("/logs")
def get_logs():
    try:
        limit = int(request.args.get("limit", "20"))
    except ValueError:
        return error_response("limit must be an integer", 400)

    if limit < 1 or limit > 200:
        return error_response("limit must be between 1 and 200", 400)

    user_id = request.args.get("user_id")
    device_id = request.args.get("device_id")

    results = auth_service.get_logs(limit=limit, user_id=user_id, device_id=device_id)
    return {
        "status": "success",
        "count": len(results),
        "logs": results,
    }, 200
