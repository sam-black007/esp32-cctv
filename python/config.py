"""Configuration settings."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "your_twilio_account_sid_here")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "your_twilio_auth_token_here")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "your_twilio_phone_number_here")
USER_PHONE_NUMBER = os.getenv("USER_PHONE_NUMBER", "+1234567890")

CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
FRAME_WIDTH = int(os.getenv("FRAME_WIDTH", "640"))
FRAME_HEIGHT = int(os.getenv("FRAME_HEIGHT", "480"))

UNKNOWN_FACE_THRESHOLD = int(os.getenv("UNKNOWN_FACE_THRESHOLD", "3"))

KNOWN_FACES_DIR = str(BASE_DIR / os.getenv("KNOWN_FACES_DIR", "known_faces"))
UNKNOWN_FACES_DIR = str(BASE_DIR / os.getenv("UNKNOWN_FACES_DIR", "unknown_faces"))
DATASET_DIR = str(BASE_DIR / "face_dataset")
KNOWN_FACES_FILE = str(BASE_DIR / "known_faces.dat")
PEOPLE_DATA_FILE = str(BASE_DIR / "people_data.json")

SMS_COOLDOWN = int(os.getenv("SMS_COOLDOWN", "300"))
PROCESS_EVERY_N_FRAMES = int(os.getenv("PROCESS_EVERY_N_FRAMES", "4"))
DETECTION_SCALE = float(os.getenv("DETECTION_SCALE", "1.0"))
RECOGNITION_TOLERANCE = float(os.getenv("RECOGNITION_TOLERANCE", "0.5"))

IS_SMS_CONFIGURED = all(
    v != "your_twilio_account_sid_here" and v != "your_twilio_auth_token_here" and v != "your_twilio_phone_number_here"
    for v in [TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER]
)
