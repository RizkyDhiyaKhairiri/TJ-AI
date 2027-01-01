"""Klien X (Twitter) — Phase 2: Data Acquisition.

Membungkus Tweepy Client agar modul lain tidak perlu tahu
detail autentikasi. Hanya membaca data publik (Bearer Token),
sesuai ketentuan X API v2.

Cara pakai:
    from data_acquisition.x_client import get_client
    client = get_client()          # None bila kredensial belum ada
"""

from __future__ import annotations

import logging
from typing import Optional

import tweepy

from config.settings import get_x_credentials

logger = logging.getLogger(__name__)


def get_client() -> Optional[tweepy.Client]:
    """Kembalikan Tweepy Client yang sudah terotentikasi.

    Menggunakan Bearer Token untuk read-only search (endpoint
    /2/tweets/search/recent). Mengembalikan None bila bearer token
    belum dikonfigurasi di .env — pemanggil wajib mengecek hasilnya
    sebelum memanggil endpoint.
    """
    creds = get_x_credentials()
    bearer = creds.get("bearer_token", "").strip()

    if not bearer:
        logger.warning(
            "X_BEARER_TOKEN belum dikonfigurasi di .env. "
            "Crawling tidak dapat dijalankan."
        )
        return None

    client = tweepy.Client(
        bearer_token=bearer,
        wait_on_rate_limit=True,   # tunggu otomatis saat rate-limit tercapai
    )
    logger.info("Tweepy Client berhasil diinisialisasi.")
    return client


def check_credentials() -> dict[str, bool | str]:
    """Periksa apakah kredensial tersedia dan valid.

    Mengembalikan dict dengan kunci:
        bearer_token_set  : bool  — apakah bearer token terisi
        client_created    : bool  — apakah client berhasil dibuat
        message           : str   — pesan status
    """
    creds = get_x_credentials()
    bearer_set = bool(creds.get("bearer_token", "").strip())

    if not bearer_set:
        return {
            "bearer_token_set": False,
            "client_created": False,
            "message": "X_BEARER_TOKEN belum diisi di .env.",
        }

    client = get_client()
    return {
        "bearer_token_set": True,
        "client_created": client is not None,
        "message": "Kredensial tersedia. Jalankan crawler untuk memulai crawling.",
    }
