"""Sinonim & variasi penulisan keluhan TransJakarta.

Digunakan oleh:
  - nlp_engine.scanner (memperluas pengenalan topik dari query)
  - data_processing.normalization (normalisasi teks tweet crawling)
  - data_processing.sentiment (menambah kata ke kamus sentimen negatif)
  - nlp_engine.translator (WHERE teks LIKE ? dengan sinonim)

Format SINONIM_KELUHAN:
  { kata_kanonik: [sinonim, variasi_penulisan, ...] }

Format VARIASI_PENULISAN:
  { variasi: kata_kanonik }  ← kebalikan dari SINONIM_KELUHAN
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 1. Kamus sinonim keluhan — kata kanonik → semua variasinya
# ---------------------------------------------------------------------------
SINONIM_KELUHAN: dict[str, list[str]] = {

    # ── Keterlambatan ───────────────────────────────────────────────────────
    "terlambat": [
        "telat", "telatt", "terlambat", "terlambatt",
        "molor", "ngaret", "ngarett", "delay",
        "lambat", "lelet", "lemot", "lama",
        "ga tepat waktu", "tidak tepat waktu",
        "ga ontime", "tidak ontime", "not on time",
        "nunggunya lama", "nunggu lama", "menunggu lama",
        "kelamaan", "lama banget", "lama bgt",
        "molor terus", "selalu telat",
        "headway panjang", "interval lama",
        "telat lg", "telat lagi",
    ],

    # ── Kepadatan / Penuh ───────────────────────────────────────────────────
    "padat": [
        "penuh", "sesak", "desak", "desak-desakan",
        "desakan", "berdesakan", "desek-desekan",
        "overload", "overcrowded", "mampet",
        "penuh bgt", "penuh banget", "penuh poll",
        "padat merayap", "numpuk", "numpuk-numpuk",
        "ga bisa naik", "tidak bisa naik",
        "pepet", "berjejal", "jejal",
        "sempit", "sumpek", "sumpek bgt",
        "seperti ikan pepes", "kayak sarden",
        "kepadatan penumpang", "banyak penumpang",
        "antrian panjang", "antri panjang",
    ],

    # ── Gangguan Teknis ─────────────────────────────────────────────────────
    "gangguan": [
        "gangguan", "gangguan teknis", "kendala teknis",
        "mogok", "breakdown", "mati mendadak",
        "berhenti mendadak", "berhenti tiba-tiba",
        "rusak", "kerusakan", "tidak berfungsi",
        "eror", "error", "trouble", "bermasalah",
        "sistem mati", "sistem error", "down",
        "tidak bisa jalan", "ga bisa jalan",
        "tidak beroperasi", "ga beroperasi",
    ],

    # ── AC Rusak / Panas ────────────────────────────────────────────────────
    "ac_rusak": [
        "ac mati", "ac rusak", "ac tidak dingin",
        "ac ga dingin", "ac ga nyala",
        "ac nya ga dingin", "pendingin rusak",
        "panas", "pengap", "gerah", "sumuk",
        "panas banget", "panas bgt",
        "kipas mati", "tidak ada ac",
        "busway panas", "bus panas",
    ],

    # ── Kotor / Tidak Bersih ────────────────────────────────────────────────
    "kotor": [
        "kotor", "kotor banget", "kotor bgt",
        "jorok", "jorok bgt", "jorok banget",
        "bau", "bau banget", "bau pesing",
        "sampah berserakan", "banyak sampah",
        "tidak bersih", "ga bersih",
        "kumuh", "kumal",
        "noda di kursi", "kursi kotor",
        "lantai kotor", "got mampet",
    ],

    # ── Petugas Tidak Ramah ─────────────────────────────────────────────────
    "petugas_kasar": [
        "petugas tidak ramah", "petugas ga ramah",
        "petugas kasar", "petugas bentak",
        "petugas membentak", "dibentak petugas",
        "petugas jutek", "petugas galak",
        "pelayanan buruk", "layanan buruk",
        "tidak profesional", "ga profesional",
        "petugas cuek", "diabaikan petugas",
        "petugas tidak membantu",
        "ga ada petugas", "tidak ada petugas",
        "petugas malas", "petugas tidur",
    ],

    # ── Kecelakaan ──────────────────────────────────────────────────────────
    "kecelakaan": [
        "kecelakaan", "tabrakan", "tabrak",
        "menabrak", "tertabrak", "ditabrak",
        "terbakar", "kebakaran", "terkena kebakaran",
        "busway terbakar", "bus terbakar",
        "insiden", "accident",
        "hampir tabrakan", "nyaris tabrakan",
        "hampir celaka",
    ],

    # ── Tidak Aman ──────────────────────────────────────────────────────────
    "tidak_aman": [
        "tidak aman", "ga aman",
        "bahaya", "berbahaya", "bahaya bgt",
        "menakutkan", "mengerikan",
        "copet", "jambret", "pencopetan",
        "pelecehan", "dilecehkan",
        "kekerasan", "perkelahian",
        "gelap", "sepi", "gelap gulita",
        "lampu mati", "CCTV mati",
        "ugal-ugalan", "ugalan",
        "pengemudi ugal",
    ],

    # ── Rute Dibatalkan / Pengalihan ────────────────────────────────────────
    "pembatalan": [
        "batal", "dibatalkan", "di-cancel", "cancel",
        "tidak ada bus", "tidak ada armada",
        "bus tidak datang", "ga ada bus",
        "dialihkan", "pengalihan rute",
        "rute berubah", "rute dialihkan",
        "tidak jalan", "ga jalan",
        "tidak beroperasi", "operasi dihentikan",
        "koridor ditutup", "jalur tutup",
    ],

    # ── Tiket / Pembayaran ──────────────────────────────────────────────────
    "tiket_error": [
        "tap error", "tap gagal", "tidak bisa tap",
        "ga bisa tap", "tap in gagal", "tap out gagal",
        "mesin rusak", "mesin tiket rusak",
        "saldo tidak terbaca", "kartu ditolak",
        "kartu error", "e-money error",
        "gate tidak terbuka", "pintu gate rusak",
        "sistem tiket mati", "tiket offline",
        "tidak bisa bayar", "ga bisa bayar",
    ],

    # ── Halte Rusak / Tidak Layak ───────────────────────────────────────────
    "halte_rusak": [
        "halte rusak", "halte kotor",
        "eskalator rusak", "lift rusak",
        "eskalator mati", "lift mati",
        "atap bocor", "halte bocor",
        "kursi rusak", "bangku rusak",
        "lampu halte mati", "penerangan gelap",
        "toilet kotor", "toilet rusak",
        "toilet mati", "wc rusak",
        "fasilitas rusak", "fasilitas tidak terawat",
    ],

    # ── Informasi Kurang Jelas ──────────────────────────────────────────────
    "info_kurang": [
        "tidak ada informasi", "ga ada info",
        "tidak ada pengumuman", "tidak ada pemberitahuan",
        "mendadak tanpa info", "tiba-tiba",
        "tidak dikasih tahu", "ga dikasih tahu",
        "kurang informasi", "minim informasi",
        "papan petunjuk rusak", "rambu tidak jelas",
        "tidak ada petunjuk", "bingung arah",
        "tidak update", "info tidak update",
        "aplikasi error", "aplikasi tidak update",
    ],
}

# ---------------------------------------------------------------------------
# 2. Lookup terbalik: variasi → kata kanonik
# ---------------------------------------------------------------------------
VARIASI_TO_KANONIK: dict[str, str] = {}
for kanonik, variasi_list in SINONIM_KELUHAN.items():
    for v in variasi_list:
        VARIASI_TO_KANONIK[v.lower()] = kanonik

# ---------------------------------------------------------------------------
# 3. Keluhan yang menunjukkan sentimen NEGATIF kuat (skor -3)
# untuk memperkaya data_processing.sentiment
# ---------------------------------------------------------------------------
KATA_NEGATIF_KUAT: dict[str, int] = {
    "mogok": -3, "breakdown": -3, "kecelakaan": -3,
    "tabrakan": -3, "terbakar": -3,
    "pelecehan": -3, "copet": -3, "jambret": -3,
    "ugal-ugalan": -3, "berbahaya": -3,
    "dialihkan mendadak": -3,
    "telat banget": -3, "telat bgt": -3,
    "nunggu lama banget": -3,
    "desek-desekan": -3, "berdesakan": -3,
    "sesak nafas": -3, "hampir pingsan": -3,
    "ga bisa napas": -3,
}

# Keluhan sentimen negatif sedang (skor -2)
KATA_NEGATIF_SEDANG: dict[str, int] = {
    "molor": -2, "ngaret": -2, "delay": -2,
    "penuh": -2, "sesak": -2, "desak": -2,
    "kotor": -2, "jorok": -2, "bau": -2,
    "rusak": -2, "gangguan": -2, "error": -2,
    "tidak ramah": -2, "kasar": -2, "jutek": -2,
    "batal": -2, "cancel": -2, "dialihkan": -2,
    "tap error": -2, "tiket error": -2,
    "eskalator mati": -2, "lift mati": -2,
    "panas": -1, "pengap": -1, "gerah": -1,
}

# Gabungan untuk memperkaya NEGATIVE_WORDS di sentiment.py
KATA_NEGATIF_TAMBAHAN: dict[str, int] = {
    **KATA_NEGATIF_KUAT,
    **KATA_NEGATIF_SEDANG,
}

# ---------------------------------------------------------------------------
# 4. Grup sinonim datar (untuk frontend resolveFollowUp)
# Format: list of list — setiap grup adalah kata-kata yang sama artinya
# ---------------------------------------------------------------------------
SINONIM_GRUP_DATAR: list[list[str]] = [
    # Keterlambatan
    ["terlambat", "telat", "delay", "molor", "ngaret", "lambat", "lelet", "lemot"],
    # Kepadatan
    ["padat", "penuh", "sesak", "desak", "berdesakan", "overload", "overcrowded"],
    # Gangguan
    ["gangguan", "mogok", "rusak", "breakdown", "error", "trouble"],
    # Kotor
    ["kotor", "jorok", "bau", "kumuh", "tidak bersih"],
    # Petugas
    ["petugas", "pengemudi", "sopir", "staff", "kondektur"],
    # Kecelakaan
    ["kecelakaan", "tabrakan", "tabrak", "insiden", "accident"],
    # Tidak aman
    ["bahaya", "berbahaya", "copet", "pelecehan", "ugal-ugalan"],
    # Halte
    ["halte", "shelter", "pemberhentian", "terminal"],
    # Koridor / rute
    ["koridor", "rute", "trayek", "jalur", "lintas"],
    # TransJakarta
    ["transjakarta", "busway", "tj", "bus tj"],
    # Tiket / bayar
    ["tiket", "tap", "kartu", "e-money", "saldo", "bayar"],
    # Jadwal
    ["jadwal", "jam", "schedule", "waktu operasi"],
]

__all__ = [
    "SINONIM_KELUHAN",
    "VARIASI_TO_KANONIK",
    "KATA_NEGATIF_TAMBAHAN",
    "KATA_NEGATIF_KUAT",
    "KATA_NEGATIF_SEDANG",
    "SINONIM_GRUP_DATAR",
]
