"""Aturan grammar dan sinonim — Phase 6: Parser.

Mendefinisikan:
- Pola intent dari urutan token (grammar rules).
- Sinonim yang belum ditangani Scanner.
- Pemetaan kata topik → keyword LIKE untuk SQL.
- Validasi slot wajib per intent.
"""

from __future__ import annotations

from nlp_engine.tokenizer import TokenType

# Import keyword topik yang diperluas dari dataset
try:
    from nlp_engine.data.keyword_topik import TOPIK_DICT as _TOPIK_DICT
    _TOPIK_TERSEDIA = True
except ImportError:
    _TOPIK_DICT = {}
    _TOPIK_TERSEDIA = False

# ---------------------------------------------------------------------------
# Topik domain → keyword SQL LIKE
# Dipakai Translator untuk membangun kondisi WHERE teks LIKE ?
#
# Nilai boleh berupa satu keyword (str) atau GRUP sinonim (list[str]).
# Grup sinonim di-OR-kan di WHERE, mis. "keterlambatan" →
#   (teks LIKE '%telat%' OR teks LIKE '%terlambat%' OR teks LIKE '%keterlambatan%')
# ---------------------------------------------------------------------------
_GRUP_KETERLAMBATAN = ["keterlambatan", "terlambat", "telat", "molor", "ngaret", "delay", "lelet"]
_GRUP_KEPADATAN     = ["penuh", "padat", "sesak", "berdesakan", "desak", "overload", "overcrowded"]
_GRUP_GANGGUAN      = ["gangguan", "mogok", "rusak", "breakdown", "error", "trouble"]
_GRUP_KEAMANAN      = ["aman", "keamanan", "copet", "pelecehan", "bahaya", "ugal"]
_GRUP_PETUGAS       = ["petugas", "pengemudi", "sopir", "kondektur", "staff"]

TOPIK_KEYWORDS: dict[str, str | list[str]] = {
    # ── Nama layanan ─────────────────────────────────────────────────────────
    "transjakarta": "transjakarta",
    "busway":       "transjakarta",
    "tj":           "transjakarta",
    "bus":          "bus",
    "mikrotrans":   "mikrotrans",
    "lrt":          "lrt",
    "jaklingko":    "jaklingko",
    "jak lingko":   "jaklingko",
    "mrt":          "mrt",
    "krl":          "krl",
    "commuter":     "krl",

    # ── Keterlambatan (grup sinonim) ──────────────────────────────────────────
    "keterlambatan": _GRUP_KETERLAMBATAN,
    "telat":         _GRUP_KETERLAMBATAN,
    "terlambat":     _GRUP_KETERLAMBATAN,
    "delay":         _GRUP_KETERLAMBATAN,
    "molor":         _GRUP_KETERLAMBATAN,
    "ngaret":        _GRUP_KETERLAMBATAN,
    "lelet":         _GRUP_KETERLAMBATAN,
    "lemot":         _GRUP_KETERLAMBATAN,
    "nunggu lama":   _GRUP_KETERLAMBATAN,
    "nunggunya lama":_GRUP_KETERLAMBATAN,
    "tidak tepat waktu": _GRUP_KETERLAMBATAN,
    "ga tepat waktu": _GRUP_KETERLAMBATAN,
    "headway":       _GRUP_KETERLAMBATAN,

    # ── Kepadatan (grup sinonim) ──────────────────────────────────────────────
    "kepadatan":    _GRUP_KEPADATAN,
    "penuh":        _GRUP_KEPADATAN,
    "padat":        _GRUP_KEPADATAN,
    "sesak":        _GRUP_KEPADATAN,
    "berdesakan":   _GRUP_KEPADATAN,
    "desak":        _GRUP_KEPADATAN,
    "overload":     _GRUP_KEPADATAN,
    "overcrowded":  _GRUP_KEPADATAN,
    "numpuk":       _GRUP_KEPADATAN,
    "macet":        "macet",
    "kemacetan":    "macet",
    "antri":        "antri",
    "antrian":      "antri",

    # ── Gangguan teknis (grup sinonim) ────────────────────────────────────────
    "mogok":        _GRUP_GANGGUAN,
    "gangguan":     _GRUP_GANGGUAN,
    "rusak":        _GRUP_GANGGUAN,
    "kerusakan":    _GRUP_GANGGUAN,
    "breakdown":    _GRUP_GANGGUAN,
    "berhenti":     "berhenti",
    "terlantar":    "terlantar",
    "mati":         _GRUP_GANGGUAN,
    "eror":         _GRUP_GANGGUAN,
    "error":        _GRUP_GANGGUAN,

    # ── Fasilitas ─────────────────────────────────────────────────────────────
    "halte":        "halte",
    "shelter":      "halte",
    "ac":           "ac",
    "fasilitas":    "fasilitas",
    "kotor":        "kotor",
    "jorok":        "kotor",
    "bersih":       "bersih",
    "panas":        "panas",
    "pengap":       "panas",
    "bocor":        "bocor",
    "pintu":        "pintu",
    "eskalator":    "eskalator",
    "lift":         "lift",
    "toilet":       "toilet",
    "wifi":         "wifi",
    "kursi":        "kursi",

    # ── Rute & koridor ────────────────────────────────────────────────────────
    "koridor":      "koridor",
    "rute":         "rute",
    "trayek":       "rute",
    "jalur":        "jalur",
    "pengalihan":   "pengalihan",
    "dialihkan":    "pengalihan",

    # ── Tarif & tiket ─────────────────────────────────────────────────────────
    "tarif":        "tarif",
    "harga":        "tarif",
    "tiket":        "tiket",
    "tap":          "tap",
    "saldo":        "saldo",
    "kartu":        "kartu",
    "flazz":        "kartu",
    "brizzi":       "kartu",
    "tapcash":      "kartu",
    "qris":         "qris",
    "bayar":        "bayar",

    # ── Petugas ───────────────────────────────────────────────────────────────
    "petugas":      _GRUP_PETUGAS,
    "pengemudi":    _GRUP_PETUGAS,
    "sopir":        _GRUP_PETUGAS,
    "kondektur":    _GRUP_PETUGAS,
    "driver":       _GRUP_PETUGAS,
    "staff":        _GRUP_PETUGAS,

    # ── Keamanan ──────────────────────────────────────────────────────────────
    "keamanan":     _GRUP_KEAMANAN,
    "aman":         _GRUP_KEAMANAN,
    "bahaya":       _GRUP_KEAMANAN,
    "copet":        _GRUP_KEAMANAN,
    "jambret":      _GRUP_KEAMANAN,
    "pelecehan":    _GRUP_KEAMANAN,
    "ugal":         _GRUP_KEAMANAN,

    # ── Kecelakaan ────────────────────────────────────────────────────────────
    "kecelakaan":   "kecelakaan",
    "tabrakan":     "tabrak",
    "tabrak":       "tabrak",
    "terbakar":     "terbakar",
    "kebakaran":    "terbakar",
    "insiden":      "kecelakaan",

    # ── Pembatalan ────────────────────────────────────────────────────────────
    "batal":        "batal",
    "cancel":       "batal",
    "dibatalkan":   "batal",

    # ── Lokasi / halte terkenal ───────────────────────────────────────────────
    "blok m":       "blok m",
    "harmoni":      "harmoni",
    "dukuh atas":   "dukuh atas",
    "semanggi":     "semanggi",
    "kuningan":     "kuningan",
    "cawang":       "cawang",
    "pulogadung":   "pulogadung",
    "kalideres":    "kalideres",
    "sudirman":     "sudirman",
    "monas":        "monas",

    # ── Opini / sentimen kata topik ───────────────────────────────────────────
    "keluhan":      "keluhan",
    "komplain":     "keluhan",
    "pujian":       "bagus",
    "kritik":       "keluhan",
    "rekomendasi":  "rekomendasi",
}

# ---------------------------------------------------------------------------
# Tambah keyword dari dataset keyword_topik.py (bila tersedia)
# Hanya menambah kata yang belum ada agar tidak overwrite entri di atas.
# ---------------------------------------------------------------------------
if _TOPIK_TERSEDIA:
    for _topik, _keywords in _TOPIK_DICT.items():
        for _kw in _keywords:
            _kw_lower = _kw.lower()
            if _kw_lower not in TOPIK_KEYWORDS:
                # Pakai nama topik kanonik sebagai nilai LIKE
                # (lebih dari satu kata → tetap daftarkan sebagai literal)
                TOPIK_KEYWORDS[_kw_lower] = _topik.replace("_", " ")

# ---------------------------------------------------------------------------
# Pola intent: urutan TokenType yang mengenali intent
# Dievaluasi dari atas ke bawah; cocok pertama dipakai.
# Setiap entri: (nama_intent, [TokenType yang WAJIB ada dalam urutan token])
# ---------------------------------------------------------------------------
INTENT_PATTERNS: list[tuple[str, list[TokenType]]] = [
    # TOP — tagar/akun terpopuler
    ("TOP", [TokenType.KATA_KUNCI_KOLOM, TokenType.KATA_KUNCI_URUTAN]),
    ("TOP", [TokenType.KATA_KUNCI_INTENT, TokenType.KATA_KUNCI_KOLOM]),

    # GROUP — kelompokkan / distribusi
    ("GROUP", [TokenType.KATA_KUNCI_INTENT]),   # kelompokkan / distribusi

    # HITUNG — berapa jumlah
    ("HITUNG", [TokenType.KATA_KUNCI_INTENT]),   # berapa / hitung / jumlah

    # TAMPIL — tampilkan / lihat / cari
    ("TAMPIL", [TokenType.KATA_KUNCI_INTENT]),
]

# Mapping nilai normalized dari intent token → canonical intent
INTENT_VALUE_MAP: dict[str, str] = {
    "HITUNG": "HITUNG",
    "TAMPIL": "TAMPIL",
    "TOP":    "TOP",
    "GROUP":  "GROUP",
}

# ---------------------------------------------------------------------------
# Slot wajib per intent (bila tidak ada, Parser meminta klarifikasi)
# ---------------------------------------------------------------------------
REQUIRED_SLOTS: dict[str, list[str]] = {
    "HITUNG": [],        # minimal tanpa filter pun bisa: "berapa jumlah tweet?"
    "TAMPIL": [],        # batas default akan diterapkan Translator
    "TOP":    [],        # kolom di-default ke 'tagar' bila tidak eksplisit
    "GROUP":  ["kolom_group"],  # harus tahu GROUP BY kolom apa
}

# ---------------------------------------------------------------------------
# Pemetaan urutan → (kolom, arah)
# Dipakai Translator untuk ORDER BY
# ---------------------------------------------------------------------------
URUTAN_MAP: dict[str, tuple[str, str]] = {
    "DESC_tanggal":        ("tanggal",        "DESC"),
    "ASC_tanggal":         ("tanggal",        "ASC"),
    "DESC_jumlah_like":    ("jumlah_like",    "DESC"),
    "DESC_jumlah_retweet": ("jumlah_retweet", "DESC"),
    "DESC_jumlah_balasan": ("jumlah_balasan", "DESC"),
}

# ---------------------------------------------------------------------------
# Nama bulan Indonesia → nomor bulan
# ---------------------------------------------------------------------------
BULAN_MAP: dict[str, int] = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "agustus": 8,
    "september": 9, "oktober": 10, "november": 11, "desember": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4,
    "jun": 6, "jul": 7, "agt": 8, "sep": 9, "okt": 10, "nov": 11, "des": 12,
}
