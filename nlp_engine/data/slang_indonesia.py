"""Kamus kata slang & singkatan bahasa Indonesia Twitter → bentuk baku.

Digunakan oleh:
  - data_processing.normalization.normalize_slang()  (preprocessing crawl)
  - nlp_engine.scanner (normalisasi query pengguna sebelum tokenisasi)

Format: {slang/singkatan: bentuk_baku}
Semua kunci dalam huruf kecil.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 1. Singkatan umum media sosial
# ---------------------------------------------------------------------------
SINGKATAN: dict[str, str] = {
    "yg": "yang", "dgn": "dengan", "dg": "dengan",
    "utk": "untuk", "bwt": "buat", "buat": "buat",
    "krn": "karena", "karna": "karena", "kren": "karena",
    "krna": "karena", "krn": "karena",
    "sdh": "sudah", "udah": "sudah", "dah": "sudah",
    "udh": "sudah", "uda": "sudah",
    "blm": "belum", "belom": "belum", "blom": "belum",
    "gak": "tidak", "ga": "tidak", "nggak": "tidak",
    "ngga": "tidak", "enggak": "tidak", "tdk": "tidak",
    "tak": "tidak", "nggk": "tidak", "gk": "tidak",
    "bgt": "banget", "bngt": "banget", "bget": "banget",
    "emg": "memang", "emang": "memang", "mmg": "memang",
    "lg": "lagi", "lgi": "lagi", "lagi": "lagi",
    "spy": "supaya", "biar": "supaya",
    "kmrn": "kemarin", "kmarin": "kemarin",
    "skrg": "sekarang", "skrang": "sekarang", "skrng": "sekarang",
    "hr": "hari", "bln": "bulan", "thn": "tahun",
    "mnt": "menit", "jm": "jam", "dtk": "detik",
    "dtg": "datang", "plg": "pulang",
    "tp": "tapi", "tpi": "tapi",
    "jg": "juga", "juga": "juga",
    "dpt": "dapat", "dapet": "dapat", "dapetin": "dapat",
    "bs": "bisa", "bsa": "bisa",
    "msh": "masih", "masi": "masih",
    "sampe": "sampai", "sampe2": "sampai", "smpai": "sampai",
    "trs": "terus", "trus": "terus", "trus2": "terus",
    "nih": "ini", "ni": "ini", "ini": "ini",
    "tuh": "itu", "tu": "itu",
    "org": "orang", "orng": "orang",
    "hrs": "harus",
    "klo": "kalau", "klo": "kalau", "klu": "kalau", "kl": "kalau",
    "kalo": "kalau", "kalu": "kalau",
    "sb": "sebab", "sbb": "sebab",
    "krg": "kurang",
    "lbh": "lebih",
    "cuma": "hanya", "cm": "hanya", "cuman": "hanya",
    "sih": "", "dong": "", "kok": "", "deh": "", "nah": "",
    "udh": "sudah", "udha": "sudah",
    "dsb": "dan sebagainya", "dll": "dan lain-lain",
    "yuk": "ayo", "yukk": "ayo", "yg": "yang",
    "gt": "begitu", "gitu": "begitu",
    "gini": "begini", "gt": "begitu",
    "knp": "kenapa", "knapa": "kenapa", "ngapa": "kenapa",
    "drpd": "daripada", "drpda": "daripada",
    "smua": "semua", "smuanya": "semua", "semuanya": "semua",
    "bbrp": "beberapa",
    "lgsg": "langsung",
    "sdgkn": "sedangkan", "pdhl": "padahal",
    "tp": "tapi", "ttg": "tentang", "tntg": "tentang",
    "nmnya": "namanya",
    "bikin": "membuat", "bikinin": "membuat",
    "ngebuat": "membuat", "ngebik": "membuat",
    "mau": "ingin", "pengen": "ingin", "pengin": "ingin",
    "pgn": "ingin",
    "capek": "lelah", "cape": "lelah",
    "sby": "surabaya",
}

# ---------------------------------------------------------------------------
# 2. Kata-kata twitter slang domain keluhan/transportasi
# ---------------------------------------------------------------------------
SLANG_KELUHAN: dict[str, str] = {
    # Delay / keterlambatan
    "molor": "terlambat", "ngaret": "terlambat", "ngaretnya": "terlambat",
    "ditinggal": "ditinggal bus", "ketinggalan": "ketinggalan bus",
    "kelewat": "terlewat", "cabut": "berangkat",
    "lelet": "lambat", "lemot": "lambat", "lemotnya": "lambat",
    # Penuh / padat
    "numpuk": "menumpuk", "numpuknya": "menumpuk",
    "desek": "desak", "desek2an": "berdesakan",
    "penuh bgt": "sangat penuh", "penuh poll": "sangat penuh",
    "sesek": "sesak", "pepet": "padat",
    "mampet": "macet", "macet poll": "sangat macet",
    "macet bgt": "sangat macet",
    # Kondisi fisik kendaraan / halte
    "rusak2": "rusak", "rusak parah": "rusak parah",
    "bocor2": "bocor", "kotor bgt": "sangat kotor",
    "amper": "hampir", "hampir aja": "hampir",
    # Petugas / layanan
    "ga bisa diandelin": "tidak dapat diandalkan",
    "ga bisa diandalkan": "tidak dapat diandalkan",
    "nggak profesional": "tidak profesional",
    "ga profesional": "tidak profesional",
    # Tiket / pembayaran
    "tap in": "tap masuk", "tap out": "tap keluar",
    "tapin": "tap masuk", "tapout": "tap keluar",
    "kartu e": "kartu elektronik",
    "flazzz": "flazz", "jakcard": "jak lingko",
    "jaklingko": "jak lingko", "jaklinko": "jak lingko",
    # Tempat / rute
    "korlas": "koridor", "korlasnya": "koridor",
    "blok m": "blok m", "blokm": "blok m",
    "semanggi": "semanggi", "kuningan": "kuningan",
    "duku atas": "duku atas", "harmoni": "harmoni",
    "kb jakbar": "kota barat jakarta",
}

# ---------------------------------------------------------------------------
# 3. Variasi penulisan nama TransJakarta
# ---------------------------------------------------------------------------
NAMA_TRANSJAKARTA: dict[str, str] = {
    "busway": "transjakarta",
    "tj": "transjakarta",
    "trans jakarta": "transjakarta",
    "transjakrta": "transjakarta",
    "transjakara": "transjakarta",
    "transjakart": "transjakarta",
    "trans jkt": "transjakarta",
    "tjkt": "transjakarta",
    "bus tj": "transjakarta",
    "transj": "transjakarta",
    "bus transjakarta": "transjakarta",
    "bus rapid transit jakarta": "transjakarta",
    "brt jakarta": "transjakarta",
}

# ---------------------------------------------------------------------------
# 4. Kata-kata positif / ekspresi kepuasan Twitter
# ---------------------------------------------------------------------------
SLANG_POSITIF: dict[str, str] = {
    "okee": "oke", "okeee": "oke", "okelah": "oke",
    "asik": "menyenangkan", "asyik": "menyenangkan",
    "yahud": "bagus", "yahut": "bagus",
    "top bgt": "sangat bagus", "top poll": "sangat bagus",
    "keren bgt": "sangat keren",
    "ajib": "bagus", "cihuy": "bagus",
    "maknyus": "enak", "jempolan": "bagus",
    "mantabs": "mantap", "mantul": "mantap betul",
    "gokil": "luar biasa", "gilak": "luar biasa",
    "kece": "keren", "kece bgt": "sangat keren",
    "wokey": "baik", "siip": "bagus",
    "GG": "bagus", "GG bgt": "sangat bagus",
    "nais": "bagus", "nice bgt": "sangat bagus",
    "apik": "bagus", "joss": "bagus",
}

# ---------------------------------------------------------------------------
# 5. Kata-kata negatif / ekspresi kekecewaan Twitter
# ---------------------------------------------------------------------------
SLANG_NEGATIF: dict[str, str] = {
    "nyebelin": "menyebalkan", "sebel": "kesal",
    "sebell": "kesal", "bete": "kesal",
    "dongkol": "kesal", "gondok": "kesal",
    "nyakitin": "menyakitkan",
    "nyusahin": "menyusahkan", "susahin": "menyusahkan",
    "ngeselin": "menjengkelkan",
    "bikin kesel": "menjengkelkan",
    "bikin emosi": "membuat emosi",
    "emosi jiwa": "sangat emosi",
    "kesel bgt": "sangat kesal",
    "benci bgt": "sangat benci",
    "jijik bgt": "sangat jijik",
    "kapok deh": "kapok", "kapok bgt": "sangat kapok",
    "kecewa bgt": "sangat kecewa",
    "parah bgt": "sangat parah",
    "ancur": "rusak parah", "hancur": "rusak parah",
    "mampus": "rusak", "babak belur": "rusak parah",
    "zonk": "gagal", "kecolongan": "gagal",
    "zonkk": "gagal",
    "ampun deh": "sangat kecewa",
    "astaga": "terkejut kecewa",
    "duh": "kecewa", "aduh": "kecewa",
    "ya ampun": "kecewa", "ya allah": "kecewa",
    "parah poll": "sangat parah",
    "gatot": "gagal total",
    "zonk": "gagal",
}

# ---------------------------------------------------------------------------
# Gabungkan semua kamus untuk kemudahan akses
# ---------------------------------------------------------------------------
SLANG_DICT_LENGKAP: dict[str, str] = {
    **SINGKATAN,
    **SLANG_KELUHAN,
    **NAMA_TRANSJAKARTA,
    **SLANG_POSITIF,
    **SLANG_NEGATIF,
}

__all__ = [
    "SINGKATAN",
    "SLANG_KELUHAN",
    "NAMA_TRANSJAKARTA",
    "SLANG_POSITIF",
    "SLANG_NEGATIF",
    "SLANG_DICT_LENGKAP",
]
