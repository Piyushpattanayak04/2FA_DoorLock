import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AppSettings:
    app_issuer: str
    block_duration_seconds: int
    max_failed_attempts: int
    log_level: str



def get_settings() -> AppSettings:
    return AppSettings(
        app_issuer=os.getenv("APP_ISSUER", "SmartLock"),
        block_duration_seconds=int(os.getenv("BLOCK_DURATION_SECONDS", "300")),
        max_failed_attempts=int(os.getenv("MAX_FAILED_ATTEMPTS", "3")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )
