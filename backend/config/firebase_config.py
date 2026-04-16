import os

import firebase_admin
from firebase_admin import credentials, firestore


_db = None


def init_firebase():
    global _db
    if _db is not None:
        return _db

    cred_path = os.getenv("FIREBASE_CREDENTIALS", "./firebase-service-account.json")

    if not os.path.exists(cred_path):
        raise FileNotFoundError(
            f"Firebase service account file not found: {cred_path}. "
            "Set FIREBASE_CREDENTIALS in your environment."
        )

    if not firebase_admin._apps:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)

    _db = firestore.client()
    return _db
