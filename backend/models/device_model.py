from dataclasses import dataclass
from datetime import datetime


@dataclass
class DeviceModel:
    device_id: str
    name: str
    user_id: str | None
    status: str
    created_at: datetime
    last_seen: datetime | None = None
    pin_hash: str | None = None
    totp_secret: str | None = None
    temporary_totp_secret: str | None = None
    temporary_totp_created_at: datetime | None = None
    pin_set: bool = False
    totp_set: bool = False
    rfid_set: bool = False

    def to_dict(self):
        return {
            "name": self.name,
            "user_id": self.user_id,
            "status": self.status,
            "created_at": self.created_at,
            "last_seen": self.last_seen,
            "pin_hash": self.pin_hash,
            "totp_secret": self.totp_secret,
            "temporary_totp_secret": self.temporary_totp_secret,
            "temporary_totp_created_at": self.temporary_totp_created_at,
            "pin_set": self.pin_set,
            "totp_set": self.totp_set,
            "rfid_set": self.rfid_set,
        }
