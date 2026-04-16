from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass
class UserModel:
    user_id: str
    name: str
    email: str
    password_hash: str
    created_at: datetime
    pin_hash: str | None = None
    totp_secret: str | None = None
    temporary_totp_secret: str | None = None
    devices: List[str] = field(default_factory=list)
    failed_attempts: int = 0
    blocked_until: datetime | None = None

    def to_dict(self):
        return {
            "name": self.name,
            "email": self.email,
            "password_hash": self.password_hash,
            "pin_hash": self.pin_hash,
            "totp_secret": self.totp_secret,
            "temporary_totp_secret": self.temporary_totp_secret,
            "created_at": self.created_at,
            "devices": self.devices,
            "failed_attempts": self.failed_attempts,
            "blocked_until": self.blocked_until,
        }
