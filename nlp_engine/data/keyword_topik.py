"""Keyword topik TransJakarta yang lengkap untuk NLP pipeline.

Digunakan oleh:
  - nlp_engine.scanner  (topik dari query pengguna)
  - nlp_engine.translator (WHERE teks LIKE ?)
  - data_processing.cleaning (deteksi relevansi tweet)

Setiap entri: (keyword_mentah, topik_normalized, grup_topik)
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Definisi topik dengan sinonim & variasi penulisan
# Format: { topik_normalized: [keyword, keyword, ...] }
# ---------------------------------------------------------------------------

TOPIK_DICT: dict[str, list[str]] = {

    # ── INFRASTRUKTUR ───────────────────────────────────────────────────────
    "halte": [
        "halte", "shelter", "stasiun bus", "terminal",
        "halte busway", "halte tj", "halte transjakarta",
        "pemberhentian", "tempat berhenti",
    ],
    "koridor": [
        "koridor", "rute", "trayek", "jalur",
        "koridor 1", "koridor 2", "koridor 3", "koridor 4",
        "koridor 5", "koridor 6", "koridor 7", "koridor 8",
        "koridor 9", "koridor 10", "koridor 11", "koridor 12",
        "koridor 13", "lintas",
    ],
    "armada": [
        "armada", "bus", "busway", "kendaraan", "unit",
        "bus tjk", "armada baru", "armada lama",
        "single bus", "articulated", "bus gandeng",
        "mikrotrans", "mikro trans", "angkot",
    ],
    "fasilitas": [
        "fasilitas", "ac", "air conditioner", "pendingin",
        "kipas", "tempat duduk", "kursi", "peron",
        "lift", "eskalator", "toilet", "musola", "mushola",
        "wifi", "usb charger", "cctv", "penerangan",
        "lampu", "atap", "pintu", "kaca",
    ],

    # ── OPERASIONAL ─────────────────────────────────────────────────────────
    "keterlambatan": [
        "telat", "terlambat", "delay", "molor", "ngaret",
        "lama", "nunggu lama", "menunggu lama",
        "tidak tepat waktu", "tidak ontime", "tidak on time",
        "telat banget", "telat bgt", "molor banget",
        "jam operasional", "headway", "interval",
    ],
    "kepadatan": [
        "padat", "penuh", "sesak", "berdesakan", "desak",
        "penumpang banyak", "overload", "overcrowded",
        "antri panjang", "antrian panjang", "numpuk",
        "macet", "kemacetan", "lalu lintas",
    ],
    "gangguan": [
        "gangguan", "mogok", "breakdown", "mati",
        "rusak", "kerusakan", "not working",
        "tidak berfungsi", "berhenti mendadak",
        "eror", "error", "trouble",
        "sistem mati", "listrik padam",
        "pintu rusak", "ac rusak", "ac mati",
    ],
    "kecelakaan": [
        "kecelakaan", "tabrakan", "tabrak", "menabrak",
        "tertabrak", "terbakar", "kebakaran",
        "insiden", "incident", "celaka",
    ],
    "pembatalan": [
        "batal", "dibatalkan", "cancel", "tidak ada bus",
        "tidak datang", "tidak beroperasi", "tutup",
        "tidak jalan", "tidak ada layanan",
    ],

    # ── JADWAL & RUTE ───────────────────────────────────────────────────────
    "jadwal": [
        "jadwal", "schedule", "jam", "waktu",
        "pagi", "siang", "sore", "malam",
        "pukul", "buka", "tutup",
        "jam pertama", "jam terakhir", "jam operasi",
    ],
    "rute": [
        "rute", "arah", "tujuan", "menuju", "dari",
        "ke", "lewat", "melalui", "transit",
        "interchange", "transfer", "naik", "turun",
        "sambung", "nyambung",
    ],

    # ── PEMBAYARAN & TIKET ──────────────────────────────────────────────────
    "tiket": [
        "tiket", "ticket", "tarif", "harga", "biaya",
        "bayar", "pembayaran", "tap", "tap in", "tap out",
        "kartu", "e-money", "kartu elektronik",
        "flazz", "brizzi", "tapcash",
        "jak lingko", "jaklingko", "jakcard",
        "kartu multi trip", "kmt",
        "saldo", "top up", "isi ulang",
        "gratis", "subsidi",
    ],

    # ── PETUGAS & LAYANAN ───────────────────────────────────────────────────
    "petugas": [
        "petugas", "pegawai", "karyawan", "staff",
        "kondektur", "driver", "pengemudi", "sopir",
        "satpam", "security", "penjaga",
        "cs", "customer service", "layanan pelanggan",
        "admin", "operator",
    ],
    "pelayanan": [
        "pelayanan", "layanan", "service", "servis",
        "pelayanan buruk", "pelayanan baik",
        "respons lambat", "respons cepat",
        "tidak responsif", "responsif",
        "profesional", "tidak profesional",
        "ramah", "tidak ramah", "kasar",
    ],

    # ── KEAMANAN & KESELAMATAN ──────────────────────────────────────────────
    "keamanan": [
        "aman", "keamanan", "safety", "keselamatan",
        "bahaya", "berbahaya", "copet", "jambret",
        "pencopetan", "pelecehan", "sexual harassment",
        "kekerasan", "perkelahian",
    ],

    # ── TEMPAT / NAMA KORIDOR SPESIFIK ──────────────────────────────────────
    "blok_m": ["blok m", "blokm", "blok m square"],
    "harmoni": ["harmoni", "harmoni central busway"],
    "monas": ["monas", "bundaran hi", "bundaran hni"],
    "semanggi": ["semanggi"],
    "kuningan": ["kuningan", "gatot subroto"],
    "cawang": ["cawang", "uki", "cawang uki"],
    "pulogadung": ["pulogadung", "pulo gadung"],
    "kalideres": ["kalideres", "kali deres"],
    "kampung_melayu": ["kampung melayu", "kampung melayu"],
    "tj_selatan": ["tanjung barat", "lebak bulus", "ps minggu", "pasar minggu"],
    "daan_mogot": ["daan mogot", "kalideres", "cengkareng"],
    "tanah_abang": ["tanah abang", "tanah abang"],
    "sudirman": ["sudirman", "dukuh atas", "tosari"],
    "glodok": ["glodok", "kota", "stasiun kota"],
    "kelapa_gading": ["kelapa gading", "sunter"],
    "bekasi": ["bekasi", "bks"],
    "depok": ["depok", "dpk"],
    "bogor": ["bogor", "bgr"],
    "tangerang": ["tangerang", "tgr"],

    # ── PROGRAM & INOVASI ───────────────────────────────────────────────────
    "jak_lingko": [
        "jak lingko", "jaklingko", "jak-lingko",
        "integrasi", "mrt", "lrt", "krl", "commuter line",
        "kereta", "integrasi moda",
    ],
    "aplikasi": [
        "aplikasi", "app", "apk", "fitur",
        "tj access", "trafi", "google maps", "waze",
        "real time", "realtime", "tracking",
    ],
    "disabilitas": [
        "difabel", "disabilitas", "kursi roda", "wheelchair",
        "lansia", "ibu hamil", "prioritas",
        "fasilitas khusus",
    ],

    # ── UMUM / OPINI ────────────────────────────────────────────────────────
    "rekomendasi": [
        "rekomendasi", "recommended", "saran", "usul",
        "minta tolong", "tolong", "harap", "mohon",
        "semoga", "mudah-mudahan",
    ],
    "pujian": [
        "bagus", "baik", "bersih", "nyaman", "cepat",
        "tepat waktu", "on time", "mantap", "keren",
        "memuaskan", "puas", "senang", "suka",
    ],
    "kritik": [
        "kritik", "masukan", "feedback", "evaluasi",
        "keluhan", "komplain", "protes", "laporan",
    ],
}

# ---------------------------------------------------------------------------
# Daftar flat untuk scanner (topik → keyword list untuk LIKE query)
# Format: { keyword: topik_normalized }
# ---------------------------------------------------------------------------
KEYWORD_TO_TOPIK: dict[str, str] = {}
for topik, keywords in TOPIK_DICT.items():
    for kw in keywords:
        KEYWORD_TO_TOPIK[kw.lower()] = topik


# ---------------------------------------------------------------------------
# Keyword untuk deteksi relevansi tweet (apakah tweet tentang TransJakarta?)
# ---------------------------------------------------------------------------
RELEVANSI_KEYWORDS: list[str] = [
    "transjakarta", "busway", "tj", "koridor", "halte",
    "bus tj", "jaklingko", "jak lingko",
    "mikrotrans",
]

__all__ = [
    "TOPIK_DICT",
    "KEYWORD_TO_TOPIK",
    "RELEVANSI_KEYWORDS",
]
