"""Definisi tipe token dan utilitas tokenisasi — Phase 5: Scanner.

Token adalah unit terkecil hasil pembacaan pertanyaan pengguna.
Setiap token punya tipe (TokenType) dan nilai (value).

Jenis token sesuai spesifikasi UAS:
  KATA              — kata biasa
  ANGKA             — bilangan (digit atau teks)
  AKUN              — @username
  TAGAR             — #hashtag
  TANDA_BACA        — , . ! ? dsb
  KATA_KUNCI_INTENT — tampilkan, hitung, berapa, tunjukkan, ...
  KATA_KUNCI_WAKTU  — hari ini, kemarin, minggu ini, tanggal, bulan, ...
  KATA_KUNCI_URUTAN — terbaru, terlama, terbanyak, terkecil, ...
  KATA_KUNCI_FILTER — negatif, positif, netral, keluhan, pujian, ...
  KATA_KUNCI_KOLOM  — like, retweet, balasan, ...
  KATA_KUNCI_LOGIKA — dan, atau, bukan, tidak, ...
  UNKNOWN           — token tidak dikenali
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    KATA               = auto()
    ANGKA              = auto()
    AKUN               = auto()
    TAGAR              = auto()
    TANDA_BACA         = auto()
    KATA_KUNCI_INTENT  = auto()
    KATA_KUNCI_WAKTU   = auto()
    KATA_KUNCI_URUTAN  = auto()
    KATA_KUNCI_FILTER  = auto()
    KATA_KUNCI_KOLOM   = auto()
    KATA_KUNCI_LOGIKA  = auto()
    KATA_KUNCI_AGREGAT = auto()   # AVG, COUNT, SUM, MAX, MIN
    KATA_KUNCI_KOMPAR  = auto()   # lebih dari, kurang dari, sama dengan
    UNKNOWN            = auto()


@dataclass
class Token:
    """Satu token hasil tokenisasi."""
    type: TokenType
    value: str        # nilai asli (dari input pengguna)
    normalized: str   # nilai dinormalisasi (lowercase, sinonim diselesaikan)

    def __repr__(self) -> str:
        if self.value == self.normalized:
            return f"Token({self.type.name}, {self.value!r})"
        return f"Token({self.type.name}, {self.value!r} -> {self.normalized!r})"


# ---------------------------------------------------------------------------
# Kamus kata kunci per kategori
# Format: kata_kunci_lowercase → nilai_normalized
# ---------------------------------------------------------------------------

# Intent: apa yang ingin dilakukan pengguna
INTENT_KEYWORDS: dict[str, str] = {
    # TAMPIL
    "tampilkan": "TAMPIL", "tampil": "TAMPIL", "lihat": "TAMPIL",
    "tunjukkan": "TAMPIL", "tunjukan": "TAMPIL", "show": "TAMPIL",
    "cari": "TAMPIL", "temukan": "TAMPIL", "ambil": "TAMPIL",
    "daftar": "TAMPIL", "list": "TAMPIL",
    "sebutkan": "TAMPIL", "perlihatkan": "TAMPIL", "ceritakan": "TAMPIL",
    "beritahu": "TAMPIL", "kasih": "TAMPIL", "get": "TAMPIL",
    "tuliskan": "TAMPIL", "beri": "TAMPIL", "data": "TAMPIL",
    "berikan": "TAMPIL", "minta": "TAMPIL", "baca": "TAMPIL",
    # HITUNG
    "hitung": "HITUNG", "berapa": "HITUNG", "jumlah": "HITUNG",
    "total": "HITUNG", "count": "HITUNG", "banyak": "HITUNG",
    "banyaknya": "HITUNG", "jumlahkan": "HITUNG", "kira": "HITUNG",
    # TOP
    "top": "TOP", "ranking": "TOP", "peringkat": "TOP",
    # GROUP
    "kelompokkan": "GROUP", "grupkan": "GROUP", "kategorikan": "GROUP",
    "klasifikasikan": "GROUP", "bagi": "GROUP", "pisahkan": "GROUP",
    "distribusi": "GROUP", "sebaran": "GROUP", "persebaran": "GROUP",
    "breakdown": "GROUP",
    # Perbandingan sentimen
    "perbandingan": "GROUP", "bandingkan": "GROUP", "banding": "GROUP",
    "komparasi": "GROUP", "compare": "GROUP",
}

# Sentimen / filter konten
FILTER_KEYWORDS: dict[str, str] = {
    "positif": "positif", "negatif": "negatif", "netral": "netral",
    "neutral": "netral",
    # Sinonim negatif — keluhan umum
    "keluhan": "negatif", "komplain": "negatif", "kritik": "negatif",
    "mengeluh": "negatif", "mengeluhkan": "negatif",
    "buruk": "negatif", "jelek": "negatif", "kecewa": "negatif",
    "kesal": "negatif", "marah": "negatif", "parah": "negatif",
    "mengecewakan": "negatif", "menyebalkan": "negatif",
    # Sinonim negatif — slang Twitter
    "nyebelin": "negatif", "sebel": "negatif", "bete": "negatif",
    "gondok": "negatif", "dongkol": "negatif",
    "zonk": "negatif", "gatot": "negatif",
    "ngeselin": "negatif", "nyusahin": "negatif",
    "ancur": "negatif", "berantakan": "negatif",
    # Sinonim negatif — domain transportasi
    "telat": "negatif", "terlambat": "negatif", "molor": "negatif",
    "ngaret": "negatif", "delay": "negatif",
    "penuh": "negatif", "sesak": "negatif", "berdesakan": "negatif",
    "overload": "negatif", "overcrowded": "negatif",
    "mogok": "negatif", "rusak": "negatif", "gangguan": "negatif",
    "breakdown": "negatif", "panas": "negatif", "pengap": "negatif",
    "kotor": "negatif", "jorok": "negatif", "bau": "negatif",
    # Sinonim positif — umum
    "pujian": "positif", "bagus": "positif", "baik": "positif",
    "senang": "positif", "puas": "positif", "mantap": "positif",
    "keren": "positif", "memuaskan": "positif", "nyaman": "positif",
    "oke": "positif", "lancar": "positif", "cepat": "positif",
    # Sinonim positif — slang Twitter
    "mantul": "positif", "gokil": "positif", "kece": "positif",
    "joss": "positif", "asik": "positif", "asyik": "positif",
    "top": "positif", "nais": "positif", "yahud": "positif",
    "ajib": "positif", "apik": "positif",
}

# Waktu
WAKTU_KEYWORDS: dict[str, str] = {
    "hari ini": "hari_ini", "today": "hari_ini",
    "kemarin": "kemarin", "kemaren": "kemarin", "yesterday": "kemarin",
    "minggu ini": "minggu_ini", "pekan ini": "minggu_ini",
    "minggu lalu": "minggu_lalu", "pekan lalu": "minggu_lalu",
    "bulan ini": "bulan_ini", "month": "bulan_ini",
    "bulan lalu": "bulan_lalu",
    "tahun ini": "tahun_ini",
    "tanggal": "tanggal",   # diikuti angka
    "bulan": "bulan",       # diikuti nama/angka bulan
    "antara": "rentang",    # rentang tanggal
    "sampai": "sampai", "hingga": "sampai",
    # "dari" dihapus dari sini — ambigu dengan "dari @akun" / "dari akun"
    # Rolling intervals — ditangani scanner multiword
    "7 hari terakhir": "n_hari_terakhir_7",
    "tujuh hari terakhir": "n_hari_terakhir_7",
    "3 hari terakhir": "n_hari_terakhir_3",
    "tiga hari terakhir": "n_hari_terakhir_3",
    "14 hari terakhir": "n_hari_terakhir_14",
    "dua minggu terakhir": "n_hari_terakhir_14",
    "30 hari terakhir": "n_hari_terakhir_30",
    "sebulan terakhir": "n_hari_terakhir_30",
    "24 jam terakhir": "n_hari_terakhir_1",
}

# Urutan / sorting
URUTAN_KEYWORDS: dict[str, str] = {
    "terbaru": "DESC_tanggal",   "terkini": "DESC_tanggal",
    "terlama": "ASC_tanggal",    "tertua": "ASC_tanggal",
    "terdahulu": "ASC_tanggal",  "pertama": "ASC_tanggal",
    "terbanyak like": "DESC_jumlah_like",
    "like terbanyak": "DESC_jumlah_like",
    "paling banyak disukai": "DESC_jumlah_like",
    "terbanyak retweet": "DESC_jumlah_retweet",
    "retweet terbanyak": "DESC_jumlah_retweet",
    "terbanyak balasan": "DESC_jumlah_balasan",
    "balasan terbanyak": "DESC_jumlah_balasan",
    "terbanyak": "DESC_jumlah_like",  # default terbanyak → like
    "terpopuler": "DESC_jumlah_like",
    "populer": "DESC_jumlah_like",
    "favorit": "DESC_jumlah_like",
}

# Kolom / metrik
KOLOM_KEYWORDS: dict[str, str] = {
    "like": "jumlah_like", "likes": "jumlah_like",
    "suka": "jumlah_like", "disukai": "jumlah_like",
    "retweet": "jumlah_retweet", "retweets": "jumlah_retweet",
    "rt": "jumlah_retweet",
    "balasan": "jumlah_balasan", "reply": "jumlah_balasan",
    "replies": "jumlah_balasan", "komentar": "jumlah_balasan",
    "tweet": "tweets",
    "teks": "teks", "isi": "teks", "konten": "teks",
    "akun": "akun", "pengguna": "akun", "user": "akun",
    "tagar": "tagar", "hashtag": "tagar", "tag": "tagar",
    "tanggal": "tanggal", "waktu": "tanggal", "hari": "tanggal",
    "sentimen": "sentimen", "emosi": "sentimen",
    "koridor": "teks",   # koridor ada di teks tweet
    # Kolom GROUP BY
    "berdasarkan": "group_by", "per": "group_by",
}

# Logika Boolean
LOGIKA_KEYWORDS: dict[str, str] = {
    "dan": "AND", "and": "AND", "serta": "AND", "juga": "AND",
    "atau": "OR",  "or": "OR",
    "bukan": "NOT", "tidak": "NOT", "selain": "NOT", "kecuali": "NOT",
    "bukan keluhan": "NOT_negatif",
}

# Agregat — AVG, MAX, MIN, SUM
AGREGAT_KEYWORDS: dict[str, str] = {
    "rata-rata": "AVG", "rerata": "AVG", "average": "AVG", "avg": "AVG",
    "mean": "AVG",
    "maksimum": "MAX", "maks": "MAX", "max": "MAX", "tertinggi": "MAX",
    "minimum": "MIN", "min": "MIN", "terendah": "MIN",
    # "total" dihapus — ambigu dengan COUNT(*); "total tweet" = COUNT, bukan SUM
}

# Komparasi numerik — lebih dari, kurang dari, sama dengan
# Nilai normalized: "GT:<kolom>", "LT:<kolom>", "GTE:<kolom>", "LTE:<kolom>"
# Kolom ditentukan dari konteks (token sebelumnya)
KOMPARASI_KEYWORDS: dict[str, str] = {
    "lebih dari": "GT",
    "lebih besar dari": "GT",
    "di atas": "GT",
    "melebihi": "GT",
    "lebih kecil dari": "LT",
    "kurang dari": "LT",
    "di bawah": "LT",
    "minimal": "GTE",
    "minimum": "GTE",
    "paling sedikit": "GTE",
    "maksimal": "LTE",
    "paling banyak": "LTE",
}

# Angka dalam kata → digit
ANGKA_KATA: dict[str, int] = {
    "nol": 0, "satu": 1, "dua": 2, "tiga": 3, "empat": 4,
    "lima": 5, "enam": 6, "tujuh": 7, "delapan": 8, "sembilan": 9,
    "sepuluh": 10, "sebelas": 11, "dua belas": 12, "dua puluh": 20,
    "lima belas": 15, "dua puluh lima": 25, "tiga puluh": 30,
    "lima puluh": 50, "seratus": 100,
}
