import logging
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from config.settings import get_settings
from models.log_model import LogModel
from models.user_model import UserModel
from services.firebase_service import FirebaseService
from services.otp_service import (
    build_provisioning_uri,
    generate_totp_secret,
    verify_totp,
)
from utils.hash_utils import hash_password, hash_pin, verify_password, verify_pin


logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self):
        self.firebase = FirebaseService()
        self.settings = get_settings()

    @staticmethod
    def _utc_now() -> datetime:
        return datetime.now(timezone.utc)

    def _log_attempt(self, user_id: str, device_id: str, status: str, reason: str):
        log = LogModel(
            user_id=user_id,
            device_id=device_id,
            status=status,
            reason=reason,
            timestamp=self._utc_now(),
        )
        self.firebase.create_log(log.to_dict())

    def register_user(self, name: str, email: str, password: str):
        existing = self.firebase.get_user_by_email(email)
        if existing:
            return None, "email already registered"

        user_id = str(uuid4())
        user = UserModel(
            user_id=user_id,
            name=name,
            email=email,
            password_hash=hash_password(password),
            created_at=self._utc_now(),
        )
        self.firebase.create_user(user_id, user.to_dict())

        return {
            "user_id": user_id,
            "name": name,
            "email": email,
        }, "user registered"

    def login_user(self, email: str, password: str):
        user = self.firebase.get_user_by_email(email)
        if not user:
            return None, "invalid credentials"

        if not verify_password(password, user["password_hash"]):
            return None, "invalid credentials"

        return {
            "user_id": user["id"],
            "devices": user.get("devices", []),
        }, "Login Success"

    def set_pin(self, user_id: str | None, device_id: str, pin: str):
        device = self.firebase.get_device(device_id)
        if not device:
            return False, "device not found", None

        resolved_user_id = (user_id or device.get("user_id") or "").strip() or None
        if not resolved_user_id:
            return False, "device not linked to user", None

        user = self.firebase.get_user(resolved_user_id)
        if not user:
            return False, "user not found", None

        if device.get("user_id") != resolved_user_id:
            return False, "device not linked to user", None

        self.firebase.update_device(
            device_id,
            {
                "pin_hash": hash_pin(pin),
                "pin_set": True,
            },
        )
        return True, "PIN updated", resolved_user_id

    def generate_otp_setup(self, user_id: str, device_id: str):
        user = self.firebase.get_user(user_id)
        if not user:
            return None, "user not found"

        device = self.firebase.get_device(device_id)
        if not device:
            return None, "device not found"

        if device.get("user_id") != user_id:
            return None, "device not linked to user"

        secret = generate_totp_secret()
        uri = build_provisioning_uri(secret, user_id, self.settings.app_issuer)

        self.firebase.update_user(
            user_id,
            {
                f"totp_secrets.{device_id}": secret,
                "temporary_totp_secret": secret,
                "totp_secret": secret,
            },
        )

        return {
            "secret": secret,
            "qr_url": uri,
        }, "OTP setup generated"

    def verify_otp_setup(self, user_id: str, device_id: str, otp: str):
        user = self.firebase.get_user(user_id)
        if not user:
            return False, "user not found"

        device = self.firebase.get_device(device_id)
        if not device:
            return False, "device not found"

        if device.get("user_id") != user_id:
            return False, "device not linked to user"

        totp_secrets = user.get("totp_secrets") or {}
        temp_secret = totp_secrets.get(device_id)
        if not temp_secret:
            return False, "otp setup not initiated"

        if not verify_totp(temp_secret, otp, valid_window=1):
            return False, "Invalid OTP"

        self.firebase.update_device(
            device_id,
            {
                "totp_set": True,
            },
        )
        return True, "OTP setup verified"

    def _is_blocked(self, user_data: dict) -> bool:
        blocked_until = user_data.get("blocked_until")
        if not blocked_until:
            return False

        if isinstance(blocked_until, datetime):
            blocked_until_dt = blocked_until
        else:
            return False

        now = self._utc_now()
        if blocked_until_dt.tzinfo is None:
            blocked_until_dt = blocked_until_dt.replace(tzinfo=timezone.utc)
        return blocked_until_dt > now

    def _reset_failures(self, user_id: str):
        self.firebase.update_user(
            user_id,
            {
                "failed_attempts": 0,
                "blocked_until": None,
            },
        )

    def _increment_failures(self, user_id: str, current_failed_attempts: int):
        failed_attempts = current_failed_attempts + 1
        updates = {"failed_attempts": failed_attempts}

        if failed_attempts >= self.settings.max_failed_attempts:
            updates["blocked_until"] = self._utc_now() + timedelta(
                seconds=self.settings.block_duration_seconds
            )
            logger.warning("User %s temporarily blocked after %d failed attempts", user_id, failed_attempts)

        self.firebase.update_user(user_id, updates)

    def verify_access(self, device_id: str, user_id: str | None, pin: str, otp: str):
        device = self.firebase.get_device(device_id)
        if not device:
            self._log_attempt(user_id or "unknown", device_id, "fail", "device_not_found")
            return False, "access denied"

        resolved_user_id = (user_id or "").strip() or device.get("user_id")
        if not resolved_user_id:
            self._log_attempt("unknown", device_id, "fail", "device_not_linked_to_user")
            return False, "access denied"

        user = self.firebase.get_user(resolved_user_id)
        if not user:
            self._log_attempt(resolved_user_id, device_id, "fail", "user_not_found")
            return False, "access denied"

        linked_user = device.get("user_id")
        if linked_user != resolved_user_id:
            self._log_attempt(resolved_user_id, device_id, "fail", "device_not_linked_to_user")
            return False, "access denied"

        pin_hash = device.get("pin_hash")
        if not pin_hash:
            self._log_attempt(resolved_user_id, device_id, "fail", "pin_not_set")
            return False, "access denied"

        if not verify_pin(pin, pin_hash):
            self._log_attempt(resolved_user_id, device_id, "fail", "invalid_pin")
            return False, "access denied"

        totp_secret = (user.get("totp_secrets") or {}).get(device_id)
        if not totp_secret:
            self._log_attempt(resolved_user_id, device_id, "fail", "otp_not_setup")
            return False, "access denied"

        if not verify_totp(totp_secret, otp, valid_window=1):
            self._log_attempt(resolved_user_id, device_id, "fail", "invalid_otp")
            return False, "access denied"

        self._log_attempt(resolved_user_id, device_id, "success", "access_granted")
        return True, "access granted"

    def get_logs(self, limit: int = 20, user_id: str | None = None, device_id: str | None = None):
        return self.firebase.get_logs(limit=limit, user_id=user_id, device_id=device_id)
