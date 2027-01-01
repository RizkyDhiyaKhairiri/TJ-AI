"""Scanner — Phase 5: Scanner.

Menerima pertanyaan bahasa Indonesia sehari-hari, mengubahnya menjadi
rangkaian Token bertipe (lihat nlp_engine/tokenizer.py).

Contoh:
    Input : "Tampilkan 5 tweet negatif tentang TransJakarta dengan like terbanyak."
    Output: [TAMPILKAN→intent, 5→ANGKA, TWEET→kolom, NEGATIF→filter,
             tentang→KATA, transjakarta→KATA, dengan→KATA,
             like→KATA_KUNCI_KOLOM, TERBANYAK→urutan]

Urutan pemrosesan:
    1. Normalisasi input (whitespace, case).
    2. Ekstraksi tagar & akun (sebelum teks dipecah, agar tidak rusak).
    3. Pecah input menjadi unit kata/angka/tanda baca.
    4. Kenali angka-dalam-kata ("lima" → 5).
    5. Kenali frasa kata kunci multi-kata ("hari ini", "minggu ini").
    6. Klasifikasikan setiap token ke TokenType.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from nlp_engine.tokenizer import (
    Token, TokenType,
    INTENT_KEYWORDS, FILTER_KEYWORDS, WAKTU_KEYWORDS,
    URUTAN_KEYWORDS, KOLOM_KEYWORDS, LOGIKA_KEYWORDS,
    AGREGAT_KEYWORDS, KOMPARASI_KEYWORDS,
    ANGKA_KATA,
)

# Normalisasi slang dari dataset — dipakai untuk query pengguna
try:
    from nlp_engine.data.slang_indonesia import SLANG_DICT_LENGKAP as _QUERY_SLANG
    from nlp_engine.data.sinonim_keluhan import VARIASI_TO_KANONIK as _VARIASI_KANONIK
except ImportError:
    _QUERY_SLANG = {}
    _VARIASI_KANONIK = {}

# Gabungkan: variasi keluhan diprioritaskan, lalu slang umum
_NORMALISASI_QUERY: dict[str, str] = {**_QUERY_SLANG, **_VARIASI_KANONIK}

logger = logging.getLogger(__name__)

# Pola regex untuk pemecahan token
_TAGAR_RE   = re.compile(r"#\w+", re.UNICODE)
_AKUN_RE    = re.compile(r"@\w+")
# Angka: digit, boleh mengandung titik/koma desimal
_ANGKA_RE   = re.compile(r"^\d+([.,]\d+)?$")
# Kata: hanya huruf (termasuk angka dalam kata seperti "5" ditangani terpisah)
_KATA_RE    = re.compile(r"^[\w\-']+$", re.UNICODE)
# Tanda baca
_PUNCT_RE   = re.compile(r"^[^\w\s]$", re.UNICODE)

# Frasa multi-kata yang harus dikenali sebelum pemecahan per kata.
# Diurutkan dari yang terpanjang agar "minggu lalu" menang atas "minggu".
_MULTIWORD_PHRASES: list[tuple[str, TokenType, str]] = [
    # urutan (paling spesifik dulu)
    ("like terbanyak",           TokenType.KATA_KUNCI_URUTAN, "DESC_jumlah_like"),
    ("terbanyak like",           TokenType.KATA_KUNCI_URUTAN, "DESC_jumlah_like"),
    ("retweet terbanyak",        TokenType.KATA_KUNCI_URUTAN, "DESC_jumlah_retweet"),
    ("terbanyak retweet",        TokenType.KATA_KUNCI_URUTAN, "DESC_jumlah_retweet"),
    ("balasan terbanyak",        TokenType.KATA_KUNCI_URUTAN, "DESC_jumlah_balasan"),
    ("terbanyak balasan",        TokenType.KATA_KUNCI_URUTAN, "DESC_jumlah_balasan"),
    ("paling baru",              TokenType.KATA_KUNCI_URUTAN, "DESC_tanggal"),
    ("paling terbaru",           TokenType.KATA_KUNCI_URUTAN, "DESC_tanggal"),
    ("paling lama",              TokenType.KATA_KUNCI_URUTAN, "ASC_tanggal"),
    ("paling terlama",           TokenType.KATA_KUNCI_URUTAN, "ASC_tanggal"),
    ("paling awal",              TokenType.KATA_KUNCI_URUTAN, "ASC_tanggal"),
    ("paling akhir",             TokenType.KATA_KUNCI_URUTAN, "DESC_tanggal"),
    ("paling banyak",            TokenType.KATA_KUNCI_URUTAN, "DESC_jumlah_like"),
    # TOP — frasa kolom+superlat harus sebelum "paling sering" agar tegar
    ("tagar paling sering",      TokenType.KATA_KUNCI_INTENT, "TOP_tagar"),
    ("tagar terbanyak",          TokenType.KATA_KUNCI_INTENT, "TOP_tagar"),
    ("tagar terpopuler",         TokenType.KATA_KUNCI_INTENT, "TOP_tagar"),
    ("tagar teratas",            TokenType.KATA_KUNCI_INTENT, "TOP_tagar"),
    ("akun paling sering",       TokenType.KATA_KUNCI_INTENT, "TOP_akun"),
    ("akun paling aktif",        TokenType.KATA_KUNCI_INTENT, "TOP_akun"),
    ("akun terbanyak",           TokenType.KATA_KUNCI_INTENT, "TOP_akun"),
    ("akun terpopuler",          TokenType.KATA_KUNCI_INTENT, "TOP_akun"),
    ("akun teratas",             TokenType.KATA_KUNCI_INTENT, "TOP_akun"),
    ("paling sering",            TokenType.KATA_KUNCI_INTENT, "TOP"),
    # group-by trigger phrases
    # pivot: perbandingan semua sentimen per tanggal (lebih spesifik, harus sebelum group_by_sentimen)
    ("perbandingan sentimen",    TokenType.KATA_KUNCI_KOLOM, "group_by_pivot"),
    ("banding sentimen",         TokenType.KATA_KUNCI_KOLOM, "group_by_pivot"),
    ("komparasi sentimen",       TokenType.KATA_KUNCI_KOLOM, "group_by_pivot"),
    ("distribusi sentimen",      TokenType.KATA_KUNCI_KOLOM, "group_by_pivot"),
    ("perbandingan jumlah",      TokenType.KATA_KUNCI_KOLOM, "group_by_pivot"),
    ("positif negatif netral",   TokenType.KATA_KUNCI_KOLOM, "group_by_pivot"),
    ("negatif positif netral",   TokenType.KATA_KUNCI_KOLOM, "group_by_pivot"),
    # group-by biasa
    ("berdasarkan sentimen",     TokenType.KATA_KUNCI_KOLOM, "group_by_sentimen"),
    ("berdasarkan tanggal",      TokenType.KATA_KUNCI_KOLOM, "group_by_tanggal"),
    ("berdasarkan akun",         TokenType.KATA_KUNCI_KOLOM, "group_by_akun"),
    ("per tanggal",              TokenType.KATA_KUNCI_KOLOM, "group_by_tanggal"),
    ("per hari",                 TokenType.KATA_KUNCI_KOLOM, "group_by_tanggal"),
    ("per sentimen",             TokenType.KATA_KUNCI_KOLOM, "group_by_sentimen"),
    ("per akun",                 TokenType.KATA_KUNCI_KOLOM, "group_by_akun"),
    # komparasi numerik (lebih dulu dari "dari" tunggal)
    ("lebih besar dari",         TokenType.KATA_KUNCI_KOMPAR, "GT"),
    ("lebih dari",               TokenType.KATA_KUNCI_KOMPAR, "GT"),
    ("kurang dari",              TokenType.KATA_KUNCI_KOMPAR, "LT"),
    ("lebih kecil dari",         TokenType.KATA_KUNCI_KOMPAR, "LT"),
    ("di atas",                  TokenType.KATA_KUNCI_KOMPAR, "GT"),
    ("di bawah",                 TokenType.KATA_KUNCI_KOMPAR, "LT"),
    ("paling sedikit",           TokenType.KATA_KUNCI_KOMPAR, "GTE"),
    # rolling time intervals (urutkan terpanjang dulu)
    ("30 hari terakhir",         TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_30"),
    ("sebulan terakhir",         TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_30"),
    ("selama 30 hari",           TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_30"),
    ("dalam 30 hari",            TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_30"),
    ("14 hari terakhir",         TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_14"),
    ("dua minggu terakhir",      TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_14"),
    ("selama 14 hari",           TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_14"),
    ("dalam 14 hari",            TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_14"),
    ("7 hari terakhir",          TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_7"),
    ("tujuh hari terakhir",      TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_7"),
    ("seminggu terakhir",        TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_7"),
    ("selama seminggu",          TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_7"),
    ("selama 7 hari",            TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_7"),
    ("dalam 7 hari",             TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_7"),
    ("seminggu ini",             TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_7"),
    ("3 hari terakhir",          TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_3"),
    ("tiga hari terakhir",       TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_3"),
    ("selama 3 hari",            TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_3"),
    ("dalam 3 hari",             TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_3"),
    ("dua hari terakhir",        TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_2"),
    ("selama 2 hari",            TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_2"),
    ("24 jam terakhir",          TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_1"),
    ("sehari terakhir",          TokenType.KATA_KUNCI_WAKTU,  "n_hari_terakhir_1"),
    # waktu tunggal
    ("hari ini",                 TokenType.KATA_KUNCI_WAKTU,  "hari_ini"),
    ("minggu ini",               TokenType.KATA_KUNCI_WAKTU,  "minggu_ini"),
    ("minggu lalu",              TokenType.KATA_KUNCI_WAKTU,  "minggu_lalu"),
    ("pekan ini",                TokenType.KATA_KUNCI_WAKTU,  "minggu_ini"),
    ("bulan ini",                TokenType.KATA_KUNCI_WAKTU,  "bulan_ini"),
    ("bulan lalu",               TokenType.KATA_KUNCI_WAKTU,  "bulan_lalu"),
    ("tahun ini",                TokenType.KATA_KUNCI_WAKTU,  "tahun_ini"),
    # agregat
    ("rata-rata",                TokenType.KATA_KUNCI_AGREGAT, "AVG"),
]

# Angka dalam kata yang terdiri dari dua kata ("dua puluh", "lima belas")
_NUMBER_PHRASES: list[str] = sorted(ANGKA_KATA.keys(), key=len, reverse=True)


@dataclass
class ScanResult:
    """Hasil Scanner: daftar token + informasi pendukung."""
    tokens: list[Token] = field(default_factory=list)
    original: str = ""
    tagar: list[str] = field(default_factory=list)   # tagar mentah, tanpa #
    akun: list[str] = field(default_factory=list)    # akun mentah, tanpa @
    errors: list[str] = field(default_factory=list)

    def filter_type(self, token_type: TokenType) -> list[Token]:
        return [t for t in self.tokens if t.type == token_type]

    def __repr__(self) -> str:
        return f"ScanResult({self.tokens!r})"


class Scanner:
    """Scanner TJ-AI: teks pertanyaan → list Token bertipe."""

    def scan(self, text: str) -> ScanResult:
        """Pindai pertanyaan pengguna dan kembalikan ScanResult."""
        result = ScanResult(original=text)

        if not text or not isinstance(text, str):
            result.errors.append("Input kosong atau bukan string.")
            return result

        # --- 1. Normalisasi whitespace, slang & lowercase kerja --------
        cleaned = " ".join(text.split())

        # Normalisasi kata slang / singkatan / variasi keluhan per kata.
        # Contoh: "busway mogok" → "transjakarta mogok",
        #         "tj telat bgt" → "transjakarta terlambat banget".
        # Kata kanonik variasi keluhan ("tidak_aman") diubah ke bentuk
        # pencarian yang dikenali parser ("tidak aman").
        if _NORMALISASI_QUERY:
            words = cleaned.split()
            normalized_words = []
            for w in words:
                nw = _NORMALISASI_QUERY.get(w.lower(), w)
                normalized_words.append(nw.replace("_", " ") if " " not in nw else nw)
            # Frasa hasil penggantian (mis. "tidak aman") bisa multi-kata;
            # pecah kembali menjadi unit kata agar tokenisasi tetap benar.
            cleaned = " ".join(
                " ".join(nw.split()) for nw in normalized_words
            )

        # --- 2. Ekstraksi tagar & akun lebih dulu --------------------
        result.tagar = [m.group(0)[1:].lower() for m in _TAGAR_RE.finditer(cleaned)]
        result.akun  = [m.group(0)[1:].lower() for m in _AKUN_RE.finditer(cleaned)]
        # Buang mention/tagar dari teks agar tidak mengganggu tokenisasi
        cleaned = _TAGAR_RE.sub(" ", cleaned)
        cleaned = _AKUN_RE.sub(" ", cleaned)

        # Buat token TAGAR dan AKUN di awal daftar
        for tag in result.tagar:
            result.tokens.append(Token(TokenType.TAGAR, tag, tag))
        for akun in result.akun:
            result.tokens.append(Token(TokenType.AKUN, akun, akun))

        # --- 3. Ganti frasa multi-kata dengan placeholder -------------
        #       agar "hari ini" tidak terpecah menjadi dua token KATA.
        placeholders: dict[str, tuple[TokenType, str]] = {}
        lower = cleaned.lower()
        for phrase, typ, val in _MULTIWORD_PHRASES:
            idx = lower.find(phrase)
            while idx != -1:
                key = f"«PH{len(placeholders)}»"
                # Ganti di teks asli dengan placeholder, panjang sama tidak wajib
                cleaned = cleaned[:idx] + key + cleaned[idx + len(phrase):]
                lower = cleaned.lower()
                placeholders[key] = (typ, val)
                idx = lower.find(phrase)

        # Angka dua kata → satu token
        for phrase in _NUMBER_PHRASES:
            if " " in phrase:
                key = f"«PH{len(placeholders)}»"
                new_lower = lower.replace(phrase, key)
                if new_lower != lower:
                    cleaned = new_lower
                    lower = new_lower
                    placeholders[key] = (TokenType.ANGKA, str(ANGKA_KATA[phrase]))

        # --- 4. Pecah menjadi unit ------------------------------------
        units = re.findall(r"«PH\d+»|[\w\-']+|[^\w\s]", cleaned)

        # --- 5. Klasifikasi tiap unit ---------------------------------
        for unit in units:
            token = self._classify(unit, placeholders)
            result.tokens.append(token)

        logger.debug("Scanner: %d token dari input.", len(result.tokens))
        return result

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _classify(
        self,
        unit: str,
        placeholders: dict[str, tuple[TokenType, str]],
    ) -> Token:
        """Tentukan TokenType satu unit token."""
        # Placeholder frasa multi-kata
        if unit.startswith("«PH"):
            typ, val = placeholders.get(unit, (TokenType.UNKNOWN, unit))
            return Token(typ, unit, val)

        lower = unit.lower()

        # Angka (digit)
        if _ANGKA_RE.match(unit):
            # Angka 4 digit dalam rentang tahun → jadikan token waktu tahun
            if re.match(r"^\d{4}$", unit) and 1900 <= int(unit) <= 2099:
                return Token(TokenType.KATA_KUNCI_WAKTU, unit, f"tahun_{unit}")
            return Token(TokenType.ANGKA, unit, unit)

        # Angka dalam kata ("lima")
        if lower in ANGKA_KATA:
            return Token(TokenType.ANGKA, unit, str(ANGKA_KATA[lower]))

        # Tanda baca
        if _PUNCT_RE.match(unit):
            return Token(TokenType.TANDA_BACA, unit, unit)

        # Kata kunci — urutan pengecekan menentukan prioritas
        if lower in LOGIKA_KEYWORDS:
            return Token(TokenType.KATA_KUNCI_LOGIKA, unit, LOGIKA_KEYWORDS[lower])
        if lower in FILTER_KEYWORDS:
            return Token(TokenType.KATA_KUNCI_FILTER, unit, FILTER_KEYWORDS[lower])
        if lower in WAKTU_KEYWORDS:
            return Token(TokenType.KATA_KUNCI_WAKTU, unit, WAKTU_KEYWORDS[lower])
        if lower in URUTAN_KEYWORDS:
            return Token(TokenType.KATA_KUNCI_URUTAN, unit, URUTAN_KEYWORDS[lower])
        if lower in AGREGAT_KEYWORDS:
            return Token(TokenType.KATA_KUNCI_AGREGAT, unit, AGREGAT_KEYWORDS[lower])
        if lower in KOMPARASI_KEYWORDS:
            return Token(TokenType.KATA_KUNCI_KOMPAR, unit, KOMPARASI_KEYWORDS[lower])
        if lower in INTENT_KEYWORDS:
            return Token(TokenType.KATA_KUNCI_INTENT, unit, INTENT_KEYWORDS[lower])
        if lower in KOLOM_KEYWORDS:
            return Token(TokenType.KATA_KUNCI_KOLOM, unit, KOLOM_KEYWORDS[lower])

        # Kata biasa
        if _KATA_RE.match(unit):
            return Token(TokenType.KATA, unit, lower)

        return Token(TokenType.UNKNOWN, unit, lower)


# ---------------------------------------------------------------------------
# Fungsi praktis
# ---------------------------------------------------------------------------

def scan(text: str) -> ScanResult:
    """Fungsi praktis: buat Scanner dan scan langsung."""
    return Scanner().scan(text)
