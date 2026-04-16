# Unified IoT Smart Lock Backend

Production-style Flask backend for onboarding users, registering ESP32 locks, linking users to devices, setting PIN and TOTP, and verifying access requests against Firestore.

## What This Backend Does

- Registers and logs in users.
- Registers devices without requiring a user at boot.
- Links a user to a device after onboarding.
- Stores per-device PIN hashes in Firestore.
- Generates Google Authenticator compatible TOTP setup URIs.
- Verifies PIN and OTP during unlock attempts.
- Logs every access verification attempt.
- Tracks setup progress (pin_set, totp_set, rfid_set) per device.

## Tech Stack

- Python 3.11+
- Flask + Flask-CORS
- Firebase Admin SDK (Firestore)
- bcrypt
- pyotp
- python-dotenv

## Project Layout

```text
backend/
  main.py
  app.py
  firebase-service-account.json
  requirements.txt
  routes/
    auth_routes.py
    user_routes.py
    device_routes.py
    otp_routes.py
    access_routes.py
    logs_routes.py
  services/
    auth_service.py
    device_service.py
    firebase_service.py
    otp_service.py
  models/
    user_model.py
    device_model.py
    log_model.py
  utils/
    hash_utils.py
    response_utils.py
  config/
    firebase_config.py
    settings.py
```

## Route Ownership

All /device/* endpoints are implemented in routes/device_routes.py.

Related business logic is implemented in:

- services/device_service.py
- services/auth_service.py

## Quick Start

### 1. Create and activate virtual environment

Windows PowerShell:

```powershell
cd d:\PROJECTS\2FA_DoorLock\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create .env in backend/:

```env
PORT=5000
FIREBASE_CREDENTIALS=./firebase-service-account.json
APP_ISSUER=SmartLock
MAX_FAILED_ATTEMPTS=3
BLOCK_DURATION_SECONDS=300
LOG_LEVEL=INFO
```

### 4. Add Firebase service account

Put your service account key in:

```text
backend/firebase-service-account.json
```

Or set FIREBASE_CREDENTIALS to a custom path.

### 5. Run server

```bash
python main.py
```

Health check:

```bash
GET http://localhost:5000/health
```

---

## Firestore Data Model

### users (document id = user_id)

```text
users/{user_id}
  name: string
  email: string
  password_hash: string
  devices: string[]
  failed_attempts: number
  blocked_until: timestamp|null
  created_at: timestamp

  # Backward-compatible fields still present in codebase
  pin_hash: string|null
  totp_secret: string|null
  temporary_totp_secret: string|null

  # Current per-device TOTP storage used for access checks
  totp_secrets: map
    <device_id>: <base32_secret>
```

### devices (document id = device_id)

```text
devices/{device_id}
  name: string
  user_id: string|null
  status: string
  created_at: timestamp
  last_seen: timestamp|null

  # Access
  pin_hash: string|null

  # Setup progress
  pin_set: boolean
  totp_set: boolean
  rfid_set: boolean

  # Legacy/compat fields (may still exist)
  totp_secret: string|null
  temporary_totp_secret: string|null
  temporary_totp_created_at: timestamp|null
```

### logs

```text
logs/{auto_id}
  user_id: string
  device_id: string
  status: success|fail
  reason: string
  timestamp: timestamp
```

---

## API Reference

Base URL: http://localhost:5000

### Auth

#### POST /auth/register

Request:

```json
{
  "name": "Piyush",
  "email": "piyush@email.com",
  "password": "user_password"
}
```

Success (201):

```json
{
  "user_id": "generated_uuid",
  "message": "user registered"
}
```

#### POST /auth/login

Request:

```json
{
  "email": "piyush@email.com",
  "password": "user_password"
}
```

Success (200):

```json
{
  "user_id": "generated_uuid",
  "devices": ["lock_01"],
  "message": "Login Success"
}
```

### Device Provisioning

#### POST /device/register

Idempotent registration. Requires only device_id and device_name.

Request:

```json
{
  "device_id": "lock_01",
  "device_name": "Main Door"
}
```

Success (200):

```json
{
  "device_id": "lock_01",
  "device_name": "Main Door",
  "status": "unlinked"
}
```

Behavior:

- If device does not exist: creates device doc with user_id = null, status = unlinked, and setup flags false.
- If device exists: updates last_seen and returns 200.

#### POST /device/link

Request:

```json
{
  "device_id": "lock_01",
  "user_id": "generated_uuid"
}
```

Success (200):

```json
{
  "success": true
}
```

Not found (404):

```json
{
  "error": "Device not found"
}
```

#### GET /device/setup-status?device_id=lock_01

Success (200):

```json
{
  "device_id": "lock_01",
  "user_id": "generated_uuid",
  "pin_set": true,
  "totp_set": false,
  "rfid_set": false,
  "setup_complete": false
}
```

#### POST /device/setup-status-update

Compatibility endpoint for setup flag updates.

Supported request formats:

1) Direct flags:

```json
{
  "device_id": "lock_01",
  "pin_set": true,
  "totp_set": false,
  "rfid_set": false
}
```

2) Lock field/value format:

```json
{
  "device_id": "lock_001",
  "field": "pin_set",
  "value": true,
  "pin": "1234"
}
```

```json
{
  "device_id": "lock_001",
  "field": "rfid_set",
  "value": true
}
```

Rules:

- device_id is required.
- At least one setup flag must be provided (either direct flags or field/value).
- field must be one of pin_set, totp_set, rfid_set when using field/value format.
- value accepts boolean-like values: true/false, 1/0, yes/no, on/off.
- If field=pin_set and pin is included, backend hashes and stores pin_hash.

Success (200):

```json
{
  "success": true,
  "device": {
    "device_id": "lock_01",
    "user_id": "generated_uuid",
    "pin_set": true,
    "totp_set": false,
    "rfid_set": false,
    "setup_complete": false
  }
}
```

#### GET /device/status?device_id=lock_01

Success (200):

```json
{
  "device_id": "lock_01",
  "status": "online",
  "user_id": "generated_uuid",
  "last_seen": "2026-04-15T02:00:00+00:00"
}
```

#### POST /device/heartbeat

Request:

```json
{
  "device_id": "lock_01",
  "status": "online"
}
```

Notes:

- Route requires both device_id and status.
- Service currently sets status to online and updates last_seen.

Success (200):

```json
{
  "ok": true
}
```

### PIN Setup

#### POST /user/set-pin

Request:

```json
{
  "device_id": "lock_01",
  "user_id": "generated_uuid",
  "pin": "1234"
}
```

Behavior:

- PIN is hashed with bcrypt (rounds=10).
- Hash is stored at devices/{device_id}.pin_hash.
- devices/{device_id}.pin_set is set to true.

Success (200):

```json
{
  "success": true
}
```

#### POST /device/set-pin

Device-facing equivalent of /user/set-pin with same required fields and behavior.

### OTP Setup

#### POST /otp/generate

Request:

```json
{
  "user_id": "generated_uuid",
  "device_id": "lock_01"
}
```

Success (200):

```json
{
  "qr_url": "otpauth://totp/SmartLock:generated_uuid?secret=BASE32_SECRET&issuer=SmartLock",
  "secret": "BASE32_SECRET"
}
```

Behavior:

- Secret is stored on user doc at totp_secrets.<device_id>.
- qr_url is Google Authenticator compatible.

#### POST /otp/verify-setup

Request:

```json
{
  "user_id": "generated_uuid",
  "device_id": "lock_01",
  "otp": "123456"
}
```

Success (200):

```json
{
  "success": true
}
```

Invalid OTP (400):

```json
{
  "error": "Invalid OTP"
}
```

Behavior:

- OTP verification uses valid_window=1.
- On success sets devices/{device_id}.totp_set = true.

### Access Verification

#### POST /access/verify

Request:

```json
{
  "device_id": "lock_01",
  "user_id": "generated_uuid",
  "pin": "1234",
  "otp": "123456"
}
```

ESP32 request (without user_id):

```json
{
  "device_id": "lock_01",
  "pin": "1234",
  "otp": "123456"
}
```

Granted (200):

```json
{
  "access": "granted"
}
```

Denied (200):

```json
{
  "access": "denied"
}
```

Behavior:

- user_id is optional; when omitted, backend resolves it from devices/{device_id}.user_id.
- If device has no linked user, returns access denied with HTTP 200.
- When user_id is provided, verifies device.user_id == user_id.
- Verifies PIN using bcrypt compare with device.pin_hash.
- Verifies OTP using user.totp_secrets[device_id] with valid_window=1.
- Wrong credentials return denied with HTTP 200.

### Logs

#### GET /logs?limit=20&user_id=<id>&device_id=<id>

Success (200):

```json
{
  "status": "success",
  "count": 2,
  "logs": [
    {
      "log_id": "auto_doc_id",
      "user_id": "generated_uuid",
      "device_id": "lock_01",
      "status": "success",
      "reason": "access_granted",
      "timestamp": "2026-04-15T02:00:00+00:00"
    }
  ]
}
```

---

## cURL Examples

### Register Device

```bash
curl -X POST http://localhost:5000/device/register \
  -H "Content-Type: application/json" \
  -d '{"device_id":"lock_01","device_name":"Main Door"}'
```

### Link Device

```bash
curl -X POST http://localhost:5000/device/link \
  -H "Content-Type: application/json" \
  -d '{"user_id":"<user_id>","device_id":"lock_01"}'
```

### Set PIN

```bash
curl -X POST http://localhost:5000/user/set-pin \
  -H "Content-Type: application/json" \
  -d '{"device_id":"lock_01","user_id":"<user_id>","pin":"1234"}'
```

### Update Setup Status (Lock Field/Value Format)

```bash
curl -X POST http://localhost:5000/device/setup-status-update \
  -H "Content-Type: application/json" \
  -d '{"device_id":"lock_001","field":"pin_set","value":true,"pin":"1234"}'
```

```bash
curl -X POST http://localhost:5000/device/setup-status-update \
  -H "Content-Type: application/json" \
  -d '{"device_id":"lock_001","field":"rfid_set","value":true}'
```

### Generate OTP

```bash
curl -X POST http://localhost:5000/otp/generate \
  -H "Content-Type: application/json" \
  -d '{"user_id":"<user_id>","device_id":"lock_01"}'
```

### Verify Access

```bash
curl -X POST http://localhost:5000/access/verify \
  -H "Content-Type: application/json" \
  -d '{"device_id":"lock_01","user_id":"<user_id>","pin":"1234","otp":"123456"}'
```

```bash
curl -X POST http://localhost:5000/access/verify \
  -H "Content-Type: application/json" \
  -d '{"device_id":"lock_01","pin":"1234","otp":"123456"}'
```

---

## End-to-End Flow

1. App registers account via /auth/register.
2. App logs in via /auth/login.
3. Device boots and registers via /device/register.
4. App links user and device via /device/link.
5. App sets PIN via /user/set-pin.
6. App starts OTP setup via /otp/generate and scans QR in Google Authenticator.
7. App confirms OTP setup via /otp/verify-setup.
8. Optional setup tracking update via /device/setup-status-update.
9. Device calls /access/verify on unlock attempt.
10. Device unlocks only when access = granted.

---

## Common Troubleshooting

### 404 on /device/setup-status-update

Cause: old server process or stale backend deployment.

Checks:

- Restart backend process.
- Confirm endpoint exists in routes/device_routes.py.
- Confirm device_bp is registered in main.py.

### PIN updates do not persist

Checks:

- Request includes device_id, user_id, and pin.
- device.user_id matches provided user_id.
- Inspect Firestore devices/{device_id} for pin_hash and pin_set.
- Use /device/setup-status to verify backend state.
- If using /device/setup-status-update, ensure payload uses either direct flags or field/value format.

### Firebase credentials error at startup

Typical message:

```text
Firebase service account file not found: <path>
```

Fix:

- Verify FIREBASE_CREDENTIALS path.
- Ensure service account JSON is readable.

---

## Security Notes

- Passwords are bcrypt hashed.
- PINs are bcrypt hashed with rounds 10.
- OTP verification uses a one-step time window.
- Keep .env and Firebase keys out of version control.
- Use HTTPS and request authentication for production device traffic.

## License

Internal/private project unless your team defines otherwise.
