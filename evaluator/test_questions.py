"""30 Pertanyaan Uji TJ-AI — Phase 10: Evaluator.

Pembagian:
  Dasar    (D01–D10): 10 pertanyaan — HITUNG/TAMPIL satu kondisi, urutan
  Menengah (M01–M14): 14 pertanyaan — filter waktu, sentimen, tagar, akun, TOP
  Lanjut   (L01–L06):  6 pertanyaan — OR, NOT, GROUP BY, AVG/MAX, rentang
  Grup     (G01–G03):  3 pertanyaan — GROUP BY distribusi sentimen/tanggal/akun

Format setiap soal:
  id           : kode unik (D01, M01, L01, G01, ...)
  pertanyaan   : kalimat bahasa Indonesia
  tingkat      : 'dasar' | 'menengah' | 'lanjut' | 'grup'
  intent       : 'HITUNG' | 'TAMPIL' | 'TOP' | 'GROUP'
  deskripsi    : penjelasan singkat yang diuji
"""

from __future__ import annotations

TEST_QUESTIONS: list[dict] = [

    # =========================================================
    # DASAR (D01–D10)
    # =========================================================
    {
        "id": "D01",
        "pertanyaan": "Berapa jumlah tweet tentang TransJakarta?",
        "tingkat": "dasar",
        "intent": "HITUNG",
        "deskripsi": "COUNT tanpa filter",
    },
    {
        "id": "D02",
        "pertanyaan": "Tampilkan 5 tweet terbaru",
        "tingkat": "dasar",
        "intent": "TAMPIL",
        "deskripsi": "SELECT ORDER BY tanggal DESC LIMIT",
    },
    {
        "id": "D03",
        "pertanyaan": "Tampilkan 5 tweet terlama",
        "tingkat": "dasar",
        "intent": "TAMPIL",
        "deskripsi": "SELECT ORDER BY tanggal ASC LIMIT",
    },
    {
        "id": "D04",
        "pertanyaan": "Tampilkan 5 tweet dengan like terbanyak",
        "tingkat": "dasar",
        "intent": "TAMPIL",
        "deskripsi": "SELECT ORDER BY jumlah_like DESC LIMIT",
    },
    {
        "id": "D05",
        "pertanyaan": "Berapa jumlah tweet negatif?",
        "tingkat": "dasar",
        "intent": "HITUNG",
        "deskripsi": "COUNT WHERE sentimen = negatif",
    },
    {
        "id": "D06",
        "pertanyaan": "Berapa tweet positif?",
        "tingkat": "dasar",
        "intent": "HITUNG",
        "deskripsi": "COUNT WHERE sentimen = positif",
    },
    {
        "id": "D07",
        "pertanyaan": "Tampilkan 5 tweet negatif",
        "tingkat": "dasar",
        "intent": "TAMPIL",
        "deskripsi": "SELECT WHERE sentimen = negatif LIMIT",
    },
    {
        "id": "D08",
        "pertanyaan": "Berapa tweet tentang keterlambatan?",
        "tingkat": "dasar",
        "intent": "HITUNG",
        "deskripsi": "COUNT WHERE teks LIKE %telat%",
    },
    {
        "id": "D09",
        "pertanyaan": "Tampilkan 10 tweet dengan retweet terbanyak",
        "tingkat": "dasar",
        "intent": "TAMPIL",
        "deskripsi": "SELECT ORDER BY jumlah_retweet DESC LIMIT",
    },
    {
        "id": "D10",
        "pertanyaan": "Berapa total tweet yang ada?",
        "tingkat": "dasar",
        "intent": "HITUNG",
        "deskripsi": "COUNT(*) tanpa filter — alias berbeda",
    },

    # =========================================================
    # MENENGAH (M01–M14)
    # =========================================================
    {
        "id": "M01",
        "pertanyaan": "Berapa tweet negatif tentang TransJakarta?",
        "tingkat": "menengah",
        "intent": "HITUNG",
        "deskripsi": "COUNT WHERE teks LIKE AND sentimen",
    },
    {
        "id": "M02",
        "pertanyaan": "Tampilkan 5 tweet negatif tentang TransJakarta dengan like terbanyak",
        "tingkat": "menengah",
        "intent": "TAMPIL",
        "deskripsi": "SELECT WHERE teks LIKE AND sentimen ORDER BY like LIMIT",
    },
    {
        "id": "M03",
        "pertanyaan": "Hitung tweet negatif kemarin",
        "tingkat": "menengah",
        "intent": "HITUNG",
        "deskripsi": "COUNT WHERE sentimen AND tanggal = kemarin",
    },
    {
        "id": "M04",
        "pertanyaan": "Tampilkan 10 tweet negatif minggu ini",
        "tingkat": "menengah",
        "intent": "TAMPIL",
        "deskripsi": "SELECT WHERE sentimen AND tanggal rentang minggu ini",
    },
    {
        "id": "M05",
        "pertanyaan": "Berapa tweet positif bulan ini?",
        "tingkat": "menengah",
        "intent": "HITUNG",
        "deskripsi": "COUNT WHERE sentimen AND tanggal rentang bulan ini",
    },
    {
        "id": "M06",
        "pertanyaan": "Tampilkan 5 tweet keluhan terbaru",
        "tingkat": "menengah",
        "intent": "TAMPIL",
        "deskripsi": "Sinonim keluhan → negatif, ORDER BY tanggal DESC",
    },
    {
        "id": "M07",
        "pertanyaan": "Tampilkan 5 tweet pujian dengan like terbanyak",
        "tingkat": "menengah",
        "intent": "TAMPIL",
        "deskripsi": "Sinonim pujian → positif",
    },
    {
        "id": "M08",
        "pertanyaan": "tagar apa yang paling sering digunakan",
        "tingkat": "menengah",
        "intent": "TOP",
        "deskripsi": "TOP tagar — GROUP BY tagar ORDER BY COUNT DESC",
    },
    {
        "id": "M09",
        "pertanyaan": "akun mana yang paling sering membahas TransJakarta",
        "tingkat": "menengah",
        "intent": "TOP",
        "deskripsi": "TOP akun — GROUP BY akun ORDER BY COUNT DESC",
    },
    {
        "id": "M10",
        "pertanyaan": "Berapa tweet tentang gangguan?",
        "tingkat": "menengah",
        "intent": "HITUNG",
        "deskripsi": "COUNT WHERE teks LIKE %gangguan%",
    },
    {
        "id": "M11",
        "pertanyaan": "Tampilkan 5 tweet tentang halte TransJakarta",
        "tingkat": "menengah",
        "intent": "TAMPIL",
        "deskripsi": "SELECT WHERE teks LIKE %halte%",
    },
    {
        "id": "M12",
        "pertanyaan": "Berapa tweet netral minggu ini?",
        "tingkat": "menengah",
        "intent": "HITUNG",
        "deskripsi": "COUNT WHERE sentimen = netral AND rentang minggu ini",
    },
    {
        "id": "M13",
        "pertanyaan": "Tampilkan 5 tweet tentang kepadatan",
        "tingkat": "menengah",
        "intent": "TAMPIL",
        "deskripsi": "SELECT WHERE teks LIKE %penuh%",
    },
    {
        "id": "M14",
        "pertanyaan": "Berapa tweet positif tentang busway?",
        "tingkat": "menengah",
        "intent": "HITUNG",
        "deskripsi": "COUNT busway (sinonim transjakarta) AND sentimen positif",
    },

    # =========================================================
    # LANJUT (L01–L06)
    # =========================================================
    {
        "id": "L01",
        "pertanyaan": "Berapa tweet positif atau netral minggu ini?",
        "tingkat": "lanjut",
        "intent": "HITUNG",
        "deskripsi": "COUNT WHERE sentimen IN (positif, netral) AND rentang",
    },
    {
        "id": "L02",
        "pertanyaan": "Tampilkan tweet yang bukan keluhan",
        "tingkat": "lanjut",
        "intent": "TAMPIL",
        "deskripsi": "SELECT WHERE sentimen != negatif (NOT)",
    },
    {
        "id": "L03",
        "pertanyaan": "Tampilkan lima tweet terlama tentang busway",
        "tingkat": "lanjut",
        "intent": "TAMPIL",
        "deskripsi": "Angka-dalam-kata lima→5, busway→transjakarta, ASC",
    },
    {
        "id": "L04",
        "pertanyaan": "Berapa tweet positif atau negatif?",
        "tingkat": "lanjut",
        "intent": "HITUNG",
        "deskripsi": "COUNT WHERE sentimen IN (positif, negatif) tanpa filter waktu",
    },
    {
        "id": "L05",
        "pertanyaan": "Tampilkan 10 tweet bukan pujian terbaru",
        "tingkat": "lanjut",
        "intent": "TAMPIL",
        "deskripsi": "NOT positif, ORDER BY tanggal DESC",
    },
    {
        "id": "L06",
        "pertanyaan": "Tampilkan tiga tweet negatif terlama tentang TransJakarta",
        "tingkat": "lanjut",
        "intent": "TAMPIL",
        "deskripsi": "Angka-dalam-kata tiga→3, negatif, ASC tanggal",
    },

    # =========================================================
    # GRUP (G01–G03)
    # =========================================================
    {
        "id": "G01",
        "pertanyaan": "kelompokkan tweet berdasarkan sentimen",
        "tingkat": "grup",
        "intent": "GROUP",
        "deskripsi": "GROUP BY sentimen ORDER BY COUNT DESC",
    },
    {
        "id": "G02",
        "pertanyaan": "distribusi tweet per tanggal",
        "tingkat": "grup",
        "intent": "GROUP",
        "deskripsi": "GROUP BY tanggal ORDER BY jumlah DESC",
    },
    {
        "id": "G03",
        "pertanyaan": "sebaran tweet per akun",
        "tingkat": "grup",
        "intent": "GROUP",
        "deskripsi": "GROUP BY akun ORDER BY jumlah DESC",
    },
]

# Indeks cepat: id → soal
QUESTIONS_BY_ID: dict[str, dict] = {q["id"]: q for q in TEST_QUESTIONS}

# Grup per tingkat
DASAR    = [q for q in TEST_QUESTIONS if q["tingkat"] == "dasar"]
MENENGAH = [q for q in TEST_QUESTIONS if q["tingkat"] == "menengah"]
LANJUT   = [q for q in TEST_QUESTIONS if q["tingkat"] == "lanjut"]
GRUP     = [q for q in TEST_QUESTIONS if q["tingkat"] == "grup"]

assert len(DASAR)    == 10, f"Harus 10 soal dasar, ada {len(DASAR)}"
assert len(MENENGAH) == 14, f"Harus 14 soal menengah, ada {len(MENENGAH)}"
assert len(LANJUT)   ==  6, f"Harus 6 soal lanjut, ada {len(LANJUT)}"
assert len(GRUP)     ==  3, f"Harus 3 soal grup, ada {len(GRUP)}"
assert len(TEST_QUESTIONS) == 33, "Total harus 33 soal"
