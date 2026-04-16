from datetime import datetime, timezone

from models.device_model import DeviceModel
from services.firebase_service import FirebaseService
from utils.hash_utils import hash_pin


class DeviceService:
    def __init__(self):
        self.firebase = FirebaseService()

    @staticmethod
    def _utc_now() -> datetime:
        return datetime.now(timezone.utc)

    def register_device(self, device_id: str, device_name: str):
        now = self._utc_now()
        existing = self.firebase.get_device(device_id)
        if existing:
            self.firebase.update_device(device_id, {"last_seen": now})
            return {
                "device_id": device_id,
                "device_name": existing.get("name", device_name),
                "status": existing.get("status", "unlinked"),
            }, "device already registered"

        device = DeviceModel(
            device_id=device_id,
            name=device_name,
            user_id=None,
            status="unlinked",
            created_at=now,
            last_seen=now,
            pin_set=False,
            totp_set=False,
            rfid_set=False,
        )
        self.firebase.create_device(device_id, device.to_dict())
        return {
            "device_id": device_id,
            "device_name": device_name,
            "status": "unlinked",
        }, "device registered"

    def link_device(self, user_id: str, device_id: str):
        device = self.firebase.get_device(device_id)
        if not device:
            return False, "Device not found"

        self.firebase.update_device(
            device_id,
            {
                "user_id": user_id,
                "status": "linked",
                "last_seen": self._utc_now(),
            },
        )
        return True, "device linked"

    def get_setup_status(self, device_id: str):
        device = self.firebase.get_device(device_id)
        if not device:
            return None, "Device not found"

        pin_set = bool(device.get("pin_set", bool(device.get("pin_hash"))))
        totp_set = bool(device.get("totp_set", False))
        rfid_set = bool(device.get("rfid_set", False))

        return {
            "device_id": device_id,
            "user_id": device.get("user_id"),
            "pin_set": pin_set,
            "totp_set": totp_set,
            "rfid_set": rfid_set,
            "setup_complete": pin_set and totp_set and rfid_set,
        }, "setup status"

    def update_setup_status(
        self,
        device_id: str,
        pin_set: bool | None = None,
        totp_set: bool | None = None,
        rfid_set: bool | None = None,
        pin: str | None = None,
    ):
        device = self.firebase.get_device(device_id)
        if not device:
            return False, "Device not found"

        updates: dict = {}
        if pin_set is not None:
            updates["pin_set"] = pin_set
        if totp_set is not None:
            updates["totp_set"] = totp_set
        if rfid_set is not None:
            updates["rfid_set"] = rfid_set

        if not updates:
            return False, "No setup status fields provided"

        # If lock sends PIN while marking pin_set=true, persist hashed PIN as well.
        if pin_set is True and pin is not None:
            pin_value = str(pin).strip()
            if not pin_value.isdigit() or not 4 <= len(pin_value) <= 12:
                return False, "pin must be numeric and 4-12 digits"
            updates["pin_hash"] = hash_pin(pin_value)

        updates["last_seen"] = self._utc_now()
        self.firebase.update_device(device_id, updates)
        return True, "setup status updated"

    def get_status(self, device_id: str):
        device = self.firebase.get_device(device_id)
        if not device:
            return None, "device not found"

        last_seen = device.get("last_seen")
        if isinstance(last_seen, datetime):
            last_seen = last_seen.isoformat()

        return {
            "device_id": device_id,
            "status": device.get("status", "offline"),
            "user_id": device.get("user_id"),
            "last_seen": last_seen,
        }, "device status"

    def heartbeat(self, device_id: str):
        device = self.firebase.get_device(device_id)
        if not device:
            return False, "Device not found"

        self.firebase.update_device(
            device_id,
            {
                "status": "online",
                "last_seen": self._utc_now(),
            },
        )
        return True, "heartbeat updated"
