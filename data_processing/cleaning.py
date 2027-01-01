"""Pembersihan teks tweet — Phase 3: Data Processing.

Tugasnya satu: terima teks kotor, kembalikan teks bersih.
Setiap fungsi kecil dan dapat diuji sendiri.

Urutan pembersihan yang direkomendasikan:
    1. remove_mentions()      — hapus @akun
    2. remove_urls()          — hapus http/https
    3. remove_rt_prefix()     — hapus awalan "RT :"
    4. remove_special_chars() — hapus karakter non-alfabet kecuali spasi
    5. remove_extra_spaces()  — normalisasi spasi

Atau pakai clean() yang menjalankan semuanya sekaligus.
"""

from __future__ import annotations

import re
import logging

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Pola regex (dikompilasi sekali agar efisien)
# ---------------------------------------------------------------------------
_MENTION_RE     = re.compile(r"@\w+")
_URL_RE         = re.compile(r"https?://\S+|www\.\S+")
_RT_PREFIX_RE   = re.compile(r"^RT\s*:\s*", re.IGNORECASE)
_HASHTAG_BODY   = re.compile(r"#(\w+)")          # pertahankan kata di dalam tagar
_SPECIAL_RE     = re.compile(r"[^\w\s]", re.UNICODE)   # hapus tanda baca non-alfanumerik
_MULTI_SPACE_RE = re.compile(r"\s+")
_EMOJI_RE       = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # emotikon wajah
    "\U0001F300-\U0001F5FF"  # simbol & piktogram
    "\U0001F680-\U0001F6FF"  # transportasi
    "\U0001F1E0-\U0001F1FF"  # bendera
    "\U00002700-\U000027BF"  # dingbats
    "\U0001F900-\U0001F9FF"  # suplemen emotikon
    "]+",
    flags=re.UNICODE,
)


# ---------------------------------------------------------------------------
# Fungsi pembersih individual
# ---------------------------------------------------------------------------

def remove_mentions(text: str) -> str:
    """Hapus semua mention (@username)."""
    return _MENTION_RE.sub("", text)


def remove_urls(text: str) -> str:
    """Hapus semua URL (http/https/www)."""
    return _URL_RE.sub("", text)


def remove_rt_prefix(text: str) -> str:
    """Hapus awalan retweet 'RT :' di awal teks."""
    return _RT_PREFIX_RE.sub("", text)


def remove_emojis(text: str) -> str:
    """Hapus karakter emoji Unicode."""
    return _EMOJI_RE.sub("", text)


def expand_hashtag(text: str) -> str:
    """Ganti #tagar menjadi kata tanpa tanda pagar.

    Contoh: '#TransJakarta' → 'TransJakarta'
    Kata di dalam tagar tetap berguna untuk analisis.
    """
    return _HASHTAG_BODY.sub(r"\1", text)


def remove_special_chars(text: str) -> str:
    """Hapus tanda baca dan karakter non-alfanumerik.

    Underscore (_) juga dihapus agar tidak tersisa dari tagar.
    """
    # Hapus karakter non-alfanumerik kecuali spasi
    text = _SPECIAL_RE.sub(" ", text)
    # Hapus underscore yang tersisa
    text = text.replace("_", " ")
    return text


def remove_extra_spaces(text: str) -> str:
    """Normalisasi spasi: ganda → tunggal, strip di ujung."""
    return _MULTI_SPACE_RE.sub(" ", text).strip()


def to_lowercase(text: str) -> str:
    """Konversi teks ke huruf kecil."""
    return text.lower()


# ---------------------------------------------------------------------------
# Pipeline lengkap
# ---------------------------------------------------------------------------

def clean(text: str, lowercase: bool = True) -> str:
    """Jalankan semua langkah pembersihan secara berurutan.

    Parameters
    ----------
    text:
        Teks tweet mentah.
    lowercase:
        Bila True (default), konversi ke huruf kecil di akhir.

    Returns
    -------
    Teks yang sudah bersih.
    """
    if not isinstance(text, str) or not text.strip():
        return ""

    text = remove_rt_prefix(text)
    text = remove_mentions(text)
    text = remove_urls(text)
    text = remove_emojis(text)
    text = expand_hashtag(text)
    text = remove_special_chars(text)
    if lowercase:
        text = to_lowercase(text)
    text = remove_extra_spaces(text)
    return text


def clean_series(series: "pd.Series", lowercase: bool = True) -> "pd.Series":  # type: ignore[name-defined]
    """Terapkan clean() ke seluruh kolom pandas Series."""
    import pandas as pd  # import lokal agar modul bisa dipakai tanpa pandas
    return series.fillna("").apply(lambda t: clean(str(t), lowercase=lowercase))
