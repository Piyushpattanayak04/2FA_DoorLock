from dataclasses import dataclass
from datetime import datetime


@dataclass
class LogModel:
    user_id: str
    device_id: str
    status: str
    reason: str
    timestamp: datetime

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "device_id": self.device_id,
            "status": self.status,
            "reason": self.reason,
            "timestamp": self.timestamp,
        }
