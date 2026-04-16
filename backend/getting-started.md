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
  -d '{"user_id":"<generated_uuid>","device_id":"lock_01"}'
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

### 7.4) Set PIN (device-led)

```bash
curl -X POST http://localhost:5000/device/set-pin \
  -H "Content-Type: application/json" \
  -d '{"device_id":"lock_01","pin":"1234"}'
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
