# Open-Voice Campus Portal (Flask + Firebase Firestore)

## Features (Matches Problem Statement)
- Public portal: students submit complaints/suggestions without login
- Issues categorized by Department + Category
- Stored in cloud database (Firebase Firestore)
- Admin dashboard shows ACTIVE issues (with Resolve button)
- Resolve updates Firestore status to "Resolved" and removes from Active list
- Optional: /all shows active + resolved
- Optional: admin password protection via .env (if ADMIN_PASSWORD is set)

---

## Step-by-step Firebase Setup

### 1) Create a Firebase Project
1. Go to Firebase Console.
2. Click **Add project**.
3. Create the project (any name).

### 2) Enable Firestore Database
1. Inside your Firebase project, go to **Build → Firestore Database**
2. Click **Create database**
3. Choose **Start in test mode** (for hackathon/demo)
4. Select your nearest location and continue

### 3) Generate Service Account Key JSON
1. In Firebase Console, click the **gear icon** → **Project settings**
2. Go to **Service accounts**
3. Click **Generate new private key**
4. Download the JSON file

### 4) Place the Key Locally (Safe Path)
Put the downloaded JSON file here:
- `firebase_key/serviceAccountKey.json`

(Do NOT upload this key to public GitHub.)

---

## How to Run (Windows)

### 1) Open project in VS Code
Open folder: `open-voice-campus-portal`

### 2) Create virtual environment
```powershell
python -m venv .venv
