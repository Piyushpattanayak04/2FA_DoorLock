from datetime import datetime
from typing import Optional

from firebase_admin import firestore

from config.firebase_config import init_firebase


class FirebaseService:
    def __init__(self):
        self.db = init_firebase()

    def get_user(self, user_id: str):
        doc = self.db.collection("users").document(user_id).get()
        if not doc.exists:
            return None
        data = doc.to_dict()
        data["id"] = doc.id
        return data

    def create_user(self, user_id: str, user_data: dict):
        self.db.collection("users").document(user_id).set(user_data)

    def get_user_by_email(self, email: str):
        query = self.db.collection("users").where("email", "==", email).limit(1)
        docs = list(query.stream())
        if not docs:
            return None
        data = docs[0].to_dict()
        data["id"] = docs[0].id
        return data

    def update_user(self, user_id: str, updates: dict):
        self.db.collection("users").document(user_id).update(updates)

    def get_device(self, device_id: str):
        doc = self.db.collection("devices").document(device_id).get()
        if not doc.exists:
            return None
        data = doc.to_dict()
        data["id"] = doc.id
        return data

    def create_device(self, device_id: str, device_data: dict):
        self.db.collection("devices").document(device_id).set(device_data)

    def update_device(self, device_id: str, updates: dict):
        self.db.collection("devices").document(device_id).update(updates)

    def link_device_to_user(self, user_id: str, device_id: str):
        self.update_user(user_id, {"devices": firestore.ArrayUnion([device_id])})
        self.update_device(device_id, {"user_id": user_id})

    def unlink_device_from_user(self, user_id: str, device_id: str):
        self.update_user(user_id, {"devices": firestore.ArrayRemove([device_id])})
        self.update_device(device_id, {"user_id": None})

    def create_log(self, log_data: dict):
        self.db.collection("logs").add(log_data)

    def get_logs(self, limit: int = 20, user_id: Optional[str] = None, device_id: Optional[str] = None):
        query = self.db.collection("logs")

        if user_id:
            query = query.where("user_id", "==", user_id)
        if device_id:
            query = query.where("device_id", "==", device_id)

        query = query.order_by("timestamp", direction="DESCENDING").limit(limit)
        docs = query.stream()

        results = []
        for doc in docs:
            item = doc.to_dict()
            item["log_id"] = doc.id
            ts = item.get("timestamp")
            if isinstance(ts, datetime):
                item["timestamp"] = ts.isoformat()
            results.append(item)
        return results
