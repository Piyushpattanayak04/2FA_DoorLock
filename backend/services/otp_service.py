import base64
import io
from datetime import datetime, timezone

import pyotp
import qrcode



def generate_totp_secret() -> str:
    return pyotp.random_base32()



def build_provisioning_uri(secret: str, user_id: str, issuer: str) -> str:
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=user_id, issuer_name=issuer)



def verify_totp(secret: str, otp: str, valid_window: int = 1) -> bool:
    totp = pyotp.TOTP(secret)
    return totp.verify(otp, valid_window=valid_window)



def provisioning_qr_base64(uri: str) -> str:
    image = qrcode.make(uri)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
