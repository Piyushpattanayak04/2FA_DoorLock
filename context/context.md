# Project Context

## Environment
- Date: April 15, 2026
- OS: Windows
- Workspace: d:\PROJECTS\2FA_DoorLock

## Backend Snapshot
Backend path: d:\PROJECTS\2FA_DoorLock\backend

Backend structure (top-level):
- app.py
- main.py
- getting-started.md
- README.md
- requirements.txt
- .env (redacted values)
- firebase-service-account.json (redacted private key and identifiers)
- config/
  - firebase_config.py
  - settings.py
- models/
  - device_model.py
  - log_model.py
  - user_model.py
- routes/
  - access_routes.py
  - auth_routes.py
  - device_routes.py
  - logs_routes.py
  - otp_routes.py
  - user_routes.py
- services/
  - auth_service.py
  - device_service.py
  - firebase_service.py
  - otp_service.py
- utils/
  - hash_utils.py
  - response_utils.py

## Sensitive Files (Redacted)
The repository includes sensitive files. Their content is not copied here.
- backend/.env
- backend/firebase-service-account.json

Redacted .env keys (values not included):
- FLASK_ENV
- FLASK_DEBUG
- PORT
- FIREBASE_CREDENTIALS
- FIREBASE_PROJECT_ID
- APP_ISSUER
- BLOCK_DURATION_SECONDS
- MAX_FAILED_ATTEMPTS
- LOG_LEVEL

## Documentation Built So Far

### backend/README.md
```md
# Unified IoT Smart Lock Backend

A modular Flask backend for a full-stack IoT smart door lock system:

- Mobile app onboarding and login
- ESP32 device provisioning and access verification
- Firebase Firestore persistence
- Google Authenticator TOTP 2FA

## Tech Stack

- Python + Flask
- Firebase Admin SDK (Firestore)
- pyotp (TOTP)
- bcrypt (password and PIN hashing)

## Project Structure

project/
  main.py
  app.py
  routes/
    auth_routes.py
    user_routes.py
    device_routes.py
    access_routes.py
    otp_routes.py
    logs_routes.py
  services/
    auth_service.py
    otp_service.py
    firebase_service.py
    device_service.py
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
  requirements.txt
  .env.example

## Step-by-Step Setup

### 1. Create and activate virtual environment

Windows PowerShell:

```powershell
cd d:\PROJECTS\2FA_DoorLock\project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
cd project
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment file

```powershell
Copy-Item .env.example .env
```

### 4. Add Firebase service account

- Download service account JSON from Firebase Console.
- Place it at `project/firebase-service-account.json`.
- Or set `FIREBASE_CREDENTIALS` in `.env` to your file path.

### 5. Run backend

```bash
python main.py
```

Health check:

```bash
GET http://localhost:5000/health
```

## Firebase Setup Guide

1. Create or open a Firebase project.
2. Enable Firestore Database.
3. Go to Project Settings > Service Accounts.
4. Generate a private key and download JSON.
5. Save the JSON file in project root.
6. Ensure `.env` points to this key.

## Firestore Data Model

users/{user_id}
- name: string
- email: string
- password_hash: string
- devices: string[]
- failed_attempts: number
- blocked_until: timestamp|null
- created_at: timestamp

devices/{device_id}
- name: string
- user_id: string|null
- status: online|offline|setup
- created_at: timestamp
- last_seen: timestamp|null
- pin_hash: string|null
- totp_secret: string|null
- temporary_totp_secret: string|null
- temporary_totp_created_at: timestamp|null

logs/{log_id}
- user_id: string
- device_id: string
- status: success|fail
- reason: string
- timestamp: timestamp

## API Endpoints

### Auth and User

#### POST /auth/register
Request:

```json
{
  "name": "Piyush",
  "email": "piyush@email.com",
  "password": "user_password"
}
```

Response:

```json
{
  "user_id": "generated_uuid",
  "message": "User registered"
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

Response:

```json
{
  "user_id": "generated_uuid",
  "devices": ["lock_01"],
  "message": "Login Success"
}
```

#### POST /user/set-pin
Request:

```json
{
  "user_id": "generated_uuid",
  "device_id": "lock_01",
  "pin": "1234"
}
```

### Device Provisioning

#### POST /device/register
Request:

```json
{
  "device_id": "lock_01",
  "device_name": "Main Door"
}
```

#### POST /device/link
Request:

```json
{
  "user_id": "generated_uuid",
  "device_id": "lock_01"
}
```

#### GET /device/status?device_id=lock_01
Returns current status, linked user, and last heartbeat.

#### POST /device/heartbeat
Request:

```json
{
  "device_id": "lock_01",
  "status": "online"
}
```

### OTP Setup

#### POST /otp/generate
Request:

```json
{
  "user_id": "generated_uuid",
  "device_id": "lock_01"
}
```

Response:

```json
{
  "secret": "BASE32_SECRET",
  "qr_url": "otpauth://totp/SmartLock:...",
  "qr_code_base64_png": "...",
  "message": "OTP setup generated"
}
```

#### POST /otp/verify-setup
Request:

```json
{
  "user_id": "generated_uuid",
  "device_id": "lock_01",
  "otp": "123456"
}
```

### Access Control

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

Response:

```json
{
  "status": "success",
  "access": "granted",
  "message": "access granted"
}
```

Or:

```json
{
  "status": "fail",
  "access": "denied",
  "message": "invalid otp"
}
```

### Logs

#### GET /logs?limit=20&user_id=<id>&device_id=<id>
Returns filtered access attempt logs.

## cURL Testing Examples

### Register user

```bash
curl -X POST http://localhost:5000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Piyush","email":"piyush@email.com","password":"user_password"}'
```

### Login

```bash
curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"piyush@email.com","password":"user_password"}'
```

### Set PIN

```bash
curl -X POST http://localhost:5000/user/set-pin \
  -H "Content-Type: application/json" \
  -d '{"user_id":"<user_id>","device_id":"lock_01","pin":"1234"}'
```

### Register device

```bash
curl -X POST http://localhost:5000/device/register \
  -H "Content-Type: application/json" \
  -d '{"device_id":"lock_01","device_name":"Main Door"}'
```

### Link device

```bash
curl -X POST http://localhost:5000/device/link \
  -H "Content-Type: application/json" \
  -d '{"user_id":"<user_id>","device_id":"lock_01"}'
```

### Generate OTP setup

```bash
curl -X POST http://localhost:5000/otp/generate \
  -H "Content-Type: application/json" \
  -d '{"user_id":"<user_id>","device_id":"lock_01"}'
```

### Verify OTP setup

```bash
curl -X POST http://localhost:5000/otp/verify-setup \
  -H "Content-Type: application/json" \
  -d '{"user_id":"<user_id>","device_id":"lock_01","otp":"123456"}'
```

### Verify access (ESP32)

```bash
curl -X POST http://localhost:5000/access/verify \
  -H "Content-Type: application/json" \
  -d '{"device_id":"lock_01","user_id":"<user_id>","pin":"1234","otp":"123456"}'
```

### Read logs

```bash
curl "http://localhost:5000/logs?limit=20&user_id=<user_id>&device_id=lock_01"
```

## End-to-End Flow (App <-> Backend <-> Device)

1. Mobile app registers account using `/auth/register`.
2. User logs in through `/auth/login`.
3. User sets door PIN for a specific device using `/user/set-pin`.
4. ESP32 registers itself using `/device/register` after local WiFi setup.
5. App links user and device via `/device/link`.
6. App initiates OTP enrollment for a specific device with `/otp/generate` and scans QR in Google Authenticator.
7. App confirms setup for that device through `/otp/verify-setup`.
8. During unlock, ESP32 sends `/access/verify` with user_id, pin, otp.
9. Backend validates device ownership + PIN hash + TOTP, logs result, and returns grant/deny.
10. ESP32 actuates lock only on `access=granted`.

## Security Notes

- Password and PIN are hashed with bcrypt.
- TOTP is verified with `valid_window=1` for minor time drift.
- Failed access attempts trigger temporary block based on env config.
- Do not commit `.env` or service account JSON.
- For production, place API behind HTTPS and add API key/JWT for device calls.
```

### backend/getting-started.md
```md
# Getting Started (Backend)

This guide covers backend-only setup for the Flask + Firebase service. It includes very detailed Firebase setup, environment configuration, and local run steps.

## Prerequisites

- Windows PowerShell (primary commands below). macOS/Linux alternatives are included where needed.
- Python 3.10+ (3.11 recommended).
- A Firebase account with access to the Firebase Console.

## Repository Layout (Backend)

The backend lives at:

- d:\PROJECTS\2FA_DoorLock\backend

Important files used in this guide:

- .env.example (template for environment variables)
- config/firebase_config.py (Firebase Admin SDK initialization)
- config/settings.py (application settings)
- requirements.txt (Python dependencies)
- main.py (entrypoint)

## 1) Create and activate a virtual environment

Windows PowerShell:

```powershell
cd d:\PROJECTS\2FA_DoorLock\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
cd /path/to/2FA_DoorLock/backend
python3 -m venv .venv
source .venv/bin/activate
```

Verify Python:

```bash
python --version
```

## 2) Install dependencies

```bash
pip install -r requirements.txt
```

Installed packages include Flask, Firebase Admin SDK, pyotp, bcrypt, and dotenv.

## 3) Create the environment file

Copy the template to .env:

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

Open .env and configure values (details below).

## 4) Firebase setup (very detailed)

You will create a Firebase project, enable Firestore, and generate a service account JSON key for the Admin SDK.

### 4.1) Create or select a Firebase project

1. Go to https://console.firebase.google.com/
2. Click Add project (or select an existing project).
3. Enter a Project name (example: smart-lock-prod).
4. If asked about Google Analytics, you can disable it for this backend.
5. Click Create project and wait for provisioning to finish.

### 4.2) Enable Firestore Database

1. In the Firebase Console, open your project.
2. In the left navigation, click Build > Firestore Database.
3. Click Create database.
4. Select Start in production mode (recommended).
5. Choose a location close to your users (for example: asia-south1).
6. Click Enable.

Note: The backend uses the Admin SDK, so it bypasses Firestore security rules. Rules still apply to client apps but not to the server.

### 4.3) Create a service account key (Admin SDK)

1. In Firebase Console, open Project settings (gear icon).
2. Go to Service accounts tab.
3. Under Firebase Admin SDK, click Generate new private key.
4. Confirm and download the JSON file.
5. Rename the file to firebase-service-account.json.

### 4.4) Place the service account file locally

Place the JSON at the backend root:

- d:\PROJECTS\2FA_DoorLock\backend\firebase-service-account.json

This matches the default in config/firebase_config.py:

- FIREBASE_CREDENTIALS defaults to ./firebase-service-account.json

If you want to keep the file elsewhere, update .env with an absolute path.

### 4.5) Verify project ID

In the Firebase Console:

1. Project settings > General.
2. Copy the Project ID (not the Project name).
3. You will put this into FIREBASE_PROJECT_ID in .env.

## 5) Configure environment variables

Open .env and set each value.

Example .env:

```
FLASK_ENV=development
FLASK_DEBUG=1
PORT=5000
FIREBASE_CREDENTIALS=./firebase-service-account.json
FIREBASE_PROJECT_ID=your-firebase-project-id
APP_ISSUER=SmartLock
BLOCK_DURATION_SECONDS=300
MAX_FAILED_ATTEMPTS=3
LOG_LEVEL=DEBUG
```

Meaning of each value:

- FLASK_ENV: Flask environment (development or production)
- FLASK_DEBUG: 1 to enable debug logging
- PORT: Port for the Flask app
- FIREBASE_CREDENTIALS: Path to the service account JSON file
- FIREBASE_PROJECT_ID: Firebase Project ID from the console
- APP_ISSUER: TOTP issuer label for OTP provisioning
- BLOCK_DURATION_SECONDS: Temporary block duration after failed attempts
- MAX_FAILED_ATTEMPTS: Max failed attempts before block
- LOG_LEVEL: Logging level (DEBUG, INFO, WARNING)

## 6) Run the backend

From backend/:

```bash
python main.py
```

You should see logs indicating Flask started and Firebase initialized.

### Health check

Open your browser or use curl:

```bash
curl http://localhost:5000/health
```

Expected response:

```json
{
  "status": "ok"
}
```

## 7) First-run verification (recommended)

### 7.1) Register a user

```bash
curl -X POST http://localhost:5000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Test User","email":"test@example.com","password":"test_password"}'
```

Expected:

```json
{
  "user_id": "<generated_uuid>",
  "message": "User registered"
}
```

### 7.2) Login

```bash
curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"test_password"}'
```

Expected:

```json
{
  "user_id": "<generated_uuid>",
  "devices": [],
  "message": "Login Success"
}
```

### 7.3) Generate OTP setup

```bash
curl -X POST http://localhost:5000/otp/generate \
  -H "Content-Type: application/json" \
  -d '{"user_id":"<generated_uuid>"}'
```

Expected:

```json
{
  "secret": "BASE32_SECRET",
  "qr_url": "otpauth://totp/SmartLock:...",
  "qr_code_base64_png": "...",
  "message": "OTP setup generated"
}
```

## 8) Troubleshooting

### Firebase service account not found

Error example:

- FileNotFoundError: Firebase service account file not found

Fix:

- Ensure firebase-service-account.json exists at backend/ or update FIREBASE_CREDENTIALS in .env with the full path.

### Permission denied or insufficient permissions

Symptoms:

- Firebase Admin SDK initializes but Firestore requests fail

Fix:

- Verify the service account key belongs to the same Firebase project in FIREBASE_PROJECT_ID.
- Regenerate the key if needed.

### Firestore not enabled

Symptoms:

- Errors when creating Firestore client or accessing collections

Fix:

- Make sure Firestore Database is enabled in the Firebase Console (Build > Firestore Database).

### Invalid .env values

Symptoms:

- App starts but settings behave unexpectedly

Fix:

- Check .env values for correct types (integers for BLOCK_DURATION_SECONDS, MAX_FAILED_ATTEMPTS).
- Restart the app after changes.

### Confirm Firebase Admin SDK connectivity

Quick check:

1. Start the backend.
2. Run the register/login API calls above.
3. In Firebase Console, open Firestore Database and confirm users/ documents are created.

## 9) Next steps

- Link a device using /device/register and /device/link.
- Use /access/verify with PIN + OTP to complete the full access flow.
```

### backend/requirements.txt
```txt
Flask==3.0.3
Flask-Cors==4.0.1
firebase-admin==6.5.0
pyotp==2.9.0
bcrypt==4.1.3
python-dotenv==1.0.1
qrcode==7.4.2
Pillow==10.4.0
```
