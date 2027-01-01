"""Normalisasi teks & tanggal tweet — Phase 3: Data Processing.

Tanggungjawab modul:
  - Normalisasi kata informal/slang bahasa Indonesia ke bentuk baku.
  - Normalisasi tanggal dari berbagai format ke ISO 8601 (YYYY-MM-DD).
  - Ekstraksi tagar dari teks tweet.
  - Normalisasi angka dalam kata (misalnya "dua" → 2).
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Optional

import pandas as pd

logger = logging.getLogger(__name__)

# Import dataset slang yang diperluas
try:
    from nlp_engine.data.slang_indonesia import SLANG_DICT_LENGKAP as _SLANG_LENGKAP
except ImportError:
    _SLANG_LENGKAP = {}

# ---------------------------------------------------------------------------
# Kamus normalisasi slang → baku
# Dapat diperluas sesuai domain TransJakarta.
# ---------------------------------------------------------------------------
SLANG_DICT: dict[str, str] = {
    # Singkatan umum
    "yg": "yang",
    "dgn": "dengan",
    "utk": "untuk",
    "krn": "karena",
    "karna": "karena",
    "sdh": "sudah",
    "udah": "sudah",
    "blm": "belum",
    "belom": "belum",
    "gak": "tidak",
    "ga": "tidak",
    "nggak": "tidak",
    "ngga": "tidak",
    "enggak": "tidak",
    "tdk": "tidak",
    "tak": "tidak",
    "bgt": "banget",
    "bngt": "banget",
    "bgt": "banget",
    "emg": "memang",
    "emang": "memang",
    "lg": "lagi",
    "lgi": "lagi",
    "spy": "supaya",
    "biar": "supaya",
    "kmrn": "kemarin",
    "kmarin": "kemarin",
    "skrg": "sekarang",
    "skrang": "sekarang",
    "sekarang": "sekarang",
    "hari ini": "hari ini",
    "hr ini": "hari ini",
    "hr": "hari",
    "bln": "bulan",
    "thn": "tahun",
    "mnt": "menit",
    "dtg": "datang",
    "nunggu": "menunggu",
    "nunggu2": "menunggu",
    "nungguin": "menunggu",
    "nunggu lama": "menunggu lama",
    "naiknya": "naik",
    "turunnya": "turun",
    "penuh bgt": "sangat penuh",
    "macet bgt": "sangat macet",
    "telat": "terlambat",
    "telatt": "terlambat",
    "tlat": "terlambat",
    "lambat": "terlambat",
    "penumpang": "penumpang",
    "org": "orang",
    "tp": "tapi",
    "tapi": "tapi",
    "tpi": "tapi",
    "jg": "juga",
    "juga": "juga",
    "dpt": "dapat",
    "dapet": "dapat",
    "dapetin": "dapat",
    "bisa": "bisa",
    "bs": "bisa",
    "msh": "masih",
    "masih": "masih",
    "sampe": "sampai",
    "sampe2": "sampai",
    "smpai": "sampai",
    "samping": "samping",
    "trs": "terus",
    "terus": "terus",
    "trus": "terus",
    "busway": "transjakarta",
    "tj": "transjakarta",
    # Domain TransJakarta
    "halte": "halte",
    "koridor": "koridor",
    "kepadatan": "padat",
    "gangguan": "gangguan",
    "mogok": "mogok",
    "rusak": "rusak",
    "penuh": "penuh",
    "sesak": "sesak",
    "desak": "desak",
    "desak2an": "berdesakan",
    "desakan": "berdesakan",
    # Gabungkan dengan dataset slang lengkap
    **_SLANG_LENGKAP,
}

# Pola tagar: #kata
_HASHTAG_RE = re.compile(r"#(\w+)", re.UNICODE)

# Angka dalam kata (sederhana, hanya 0–10)
_ANGKA_KATA: dict[str, int] = {
    "nol": 0, "satu": 1, "dua": 2, "tiga": 3, "empat": 4,
    "lima": 5, "enam": 6, "tujuh": 7, "delapan": 8, "sembilan": 9,
    "sepuluh": 10,
}


# ---------------------------------------------------------------------------
# Normalisasi teks
# ---------------------------------------------------------------------------

def normalize_slang(text: str) -> str:
    """Ganti kata slang/singkatan dengan bentuk baku.

    Pencocokan dilakukan per kata (word-boundary) agar tidak mengganti
    bagian tengah kata.
    """
    if not text:
        return text
    words = text.split()
    normalized = [SLANG_DICT.get(w.lower(), w) for w in words]
    return " ".join(normalized)


def normalize_whitespace(text: str) -> str:
    """Normalisasi spasi dan baris baru."""
    return " ".join(text.split())


def normalize_repeated_chars(text: str, max_repeat: int = 2) -> str:
    """Kurangi pengulangan karakter berlebih.

    Contoh: 'lambaaaat' → 'lambaat' (max_repeat=2)
    """
    pattern = re.compile(r"(.)\1{" + str(max_repeat) + r",}", re.UNICODE)
    return pattern.sub(r"\1" * max_repeat, text)


def normalize_text(text: str) -> str:
    """Jalankan semua normalisasi teks secara berurutan."""
    if not isinstance(text, str):
        return ""
    text = normalize_repeated_chars(text)
    text = normalize_slang(text)
    text = normalize_whitespace(text)
    return text


def normalize_text_series(series: pd.Series) -> pd.Series:
    """Terapkan normalize_text() ke pandas Series."""
    return series.fillna("").apply(normalize_text)


# ---------------------------------------------------------------------------
# Normalisasi tanggal
# ---------------------------------------------------------------------------

_DATE_FORMATS = [
    "%Y-%m-%dT%H:%M:%S%z",   # ISO 8601 dengan timezone (dari X API)
    "%Y-%m-%dT%H:%M:%S.%f%z",
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
]


def normalize_date(date_str: str) -> str:
    """Konversi string tanggal ke format YYYY-MM-DD.

    Mengembalikan string kosong bila format tidak dikenali.
    """
    if not date_str or not isinstance(date_str, str):
        return ""

    for fmt in _DATE_FORMATS:
        try:
            dt = datetime.strptime(date_str.strip(), fmt)
            # Konversi ke UTC lalu ambil tanggalnya
            if dt.tzinfo is not None:
                dt = dt.astimezone(timezone.utc)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue

    logger.debug("Format tanggal tidak dikenali: '%s'", date_str)
    return ""


def normalize_date_series(series: pd.Series) -> pd.Series:
    """Terapkan normalize_date() ke pandas Series."""
    return series.fillna("").apply(normalize_date)


# ---------------------------------------------------------------------------
# Ekstraksi tagar
# ---------------------------------------------------------------------------

def extract_hashtags(text: str) -> list[str]:
    """Ekstrak semua tagar dari teks, dikembalikan dalam huruf kecil.

    Contoh: 'Naik #TransJakarta #busway' → ['transjakarta', 'busway']
    """
    return [tag.lower() for tag in _HASHTAG_RE.findall(text)]


def extract_hashtags_series(series: pd.Series) -> pd.Series:
    """Terapkan extract_hashtags() ke pandas Series.

    Mengembalikan Series berisi list tagar per baris.
    """
    return series.fillna("").apply(extract_hashtags)


# ---------------------------------------------------------------------------
# Normalisasi angka dalam kata
# ---------------------------------------------------------------------------

def normalize_number_words(text: str) -> str:
    """Ganti angka dalam kata dengan angka digit.

    Contoh: 'tunggu dua jam' → 'tunggu 2 jam'
    Hanya angka 0–10 yang didukung.
    """
    words = text.split()
    result = []
    for w in words:
        lower = w.lower()
        if lower in _ANGKA_KATA:
            result.append(str(_ANGKA_KATA[lower]))
        else:
            result.append(w)
    return " ".join(result)
