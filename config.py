# config.py

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "@shKing98935",
    "database": "attendance_db"
}

import os
import json

# Define the path to settings.json
SETTINGS_FILE = 'settings.json'

def load_app_settings():
    settings = {}
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r') as f:
                settings = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: Could not decode {SETTINGS_FILE}. Using default settings.")
    
    return {
        "AUTO_CHECKOUT_ENABLED": settings.get("AUTO_CHECKOUT_ENABLED", False),
        "AUTO_CHECKOUT_DELAY": settings.get("AUTO_CHECKOUT_DELAY", 60)
    }

_app_settings = load_app_settings()

SECRET_KEY = "attendance_secret_key"
# ===============================
# DATABASE CONFIG
# ===============================

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "@shKing98935",
    "database": "attendance_db"
}


# ===============================
# CAMERA SETTINGS (🔥 NEW)
# ===============================

# Default camera indexes
# (0 = laptop cam, 1 = phone cam via Phone Link / DroidCam etc.)

REGISTER_CAMERA_INDEX = 0      # Student Register camera
LIVE_CAMERA_INDEX = 0          # Live Attendance camera


# ===============================
# AUTO CHECKOUT SETTINGS
# ===============================

AUTO_CHECKOUT_ENABLED = _app_settings["AUTO_CHECKOUT_ENABLED"]
AUTO_CHECKOUT_DELAY = _app_settings["AUTO_CHECKOUT_DELAY"]

