"""Configuracion central del proyecto."""

import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

PIPEDRIVE_API_TOKEN = os.getenv("PIPEDRIVE_API_TOKEN", "")
PIPEDRIVE_BASE_URL = "https://api.pipedrive.com/v1"

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback")
GOOGLE_SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

GOOGLE_SPREADSHEET_ID = os.getenv("GOOGLE_SPREADSHEET_ID", "")
GOOGLE_SHEET_NAME = os.getenv("GOOGLE_SHEET_NAME", "Deals")

APP_SECRET_KEY = os.getenv("APP_SECRET_KEY", "clave-default-cambiar")
DATABASE_PATH = BASE_DIR / "sync.db"
SYNC_INTERVAL_MINUTES = int(os.getenv("SYNC_INTERVAL_MINUTES", "5"))

FIELD_MAPPING_PATH = BASE_DIR / "field_mapping.json"


def load_field_mapping() -> dict:
    """Carga el mapeo de campos desde JSON."""
    with open(FIELD_MAPPING_PATH, "r", encoding="utf-8") as f:
        return json.load(f)
