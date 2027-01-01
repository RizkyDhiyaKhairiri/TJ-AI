"""Konfigurasi pusat TJ-AI.

Membaca nilai dari environment (.env bila ada) dan menyediakan
konstanta yang dipakai seluruh modul. Tidak ada logika lain di sini
agar mudah dijelaskan saat demo.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Muat .env dari root proyek (kalau ada).
ROOT_DIR = Path(__file__).resolve().parents[1]  # TJ-AI/config/settings.py → TJ-AI/
load_dotenv(ROOT_DIR / ".env")

# ---------------------------------------------------------------------------
# Identitas aplikasi
# ---------------------------------------------------------------------------
APP_NAME = os.getenv("APP_NAME", "TJ-AI")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DATABASE_PATH = ROOT_DIR / os.getenv("DATABASE_PATH", "database/tj_ai.db")

# ---------------------------------------------------------------------------
# Dataset
# ---------------------------------------------------------------------------
DATASET_RAW_DIR = ROOT_DIR / "datasets" / "raw"
DATASET_PROCESSED_DIR = ROOT_DIR / "datasets" / "processed"
DATASET_EVALUATION_DIR = ROOT_DIR / "datasets" / "evaluation"

# Pastikan folder dataset tersedia.
for _dir in (DATASET_RAW_DIR, DATASET_PROCESSED_DIR, DATASET_EVALUATION_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Data acquisition (Phase 2)
# ---------------------------------------------------------------------------
X_SEARCH_KEYWORDS = [
    k.strip()
    for k in os.getenv(
        "X_SEARCH_KEYWORDS",
        "TransJakarta,busway,halte TransJakarta,koridor TransJakarta,Rute TransJakarta, keluhan transjakarta,transjakarta rusak,transjakarta mogok,transjakarta macet,transjakarta gangguan,transjakarta padat,transjakarta terlambat,transjakarta mogok di jalan,transjakarta mogok di halte,busway rusak,busway mogok,busway macet,busway gangguan,busway padat,busway terlambat,busway mogok di jalan,busway mogok di halte,"
        "bus TransJakarta terlambat,TransJakarta gangguan,TransJakarta padat, TransJakarta macet, TransJakarta mogok,TransJakarta rusak,TransJakarta mogok di jalan,TransJakarta mogok di halte,",
    ).split(",")
    if k.strip()
]

# Batas jumlah tweet minimal yang wajib dikumpulkan (ketentuan UAS).
MINIMUM_TWEETS = 200

# ---------------------------------------------------------------------------
# Palet warna antarmuka (Phase 11)
# ---------------------------------------------------------------------------
UI_COLORS = {
    "putih": "#FFFFFF",
    "biru_utama": "#0877C9",
    "biru_muda": "#EAF4FB",
    "biru_gelap": "#075A99",
    "abu_abu": "#F3F6F8",
}


def get_x_credentials() -> dict[str, str]:
    """Kembalikan kredensial X dari environment.

    Mendukung dua metode:
    1. Cookie-based (twikit): X_AUTH_TOKEN + X_CT0
    2. API resmi (Tweepy): X_BEARER_TOKEN
    """
    return {
        # Cookie-based auth (twikit)
        "auth_token": os.getenv("X_AUTH_TOKEN", "").strip(),
        "ct0":        os.getenv("X_CT0", "").strip(),
        # API resmi
        "bearer_token":       os.getenv("X_BEARER_TOKEN", ""),
        "api_key":            os.getenv("X_API_KEY", ""),
        "api_secret":         os.getenv("X_API_SECRET", ""),
        "access_token":       os.getenv("X_ACCESS_TOKEN", ""),
        "access_token_secret": os.getenv("X_ACCESS_TOKEN_SECRET", ""),
    }
