"""Klasifikasi sentimen tweet — Phase 3: Data Processing.

Metode: Lexicon-based (kamus kata positif/negatif bahasa Indonesia).

Alasan memilih lexicon-based:
- Tidak memerlukan data latih berlabel (penting untuk proyek UAS).
- Transparan dan mudah dijelaskan saat demo.
- Cukup akurat untuk domain keluhan/pujian transportasi publik.
- Dapat dikembangkan ke model ML/IndoBERT di fase berikutnya.

Kelas sentimen:
- positif  : skor > 0
- negatif  : skor < 0
- netral   : skor = 0

Cara pakai:
    from data_processing.sentiment import classify, classify_series
    label = classify("pelayanan transjakarta sangat bagus")  # 'positif'
    df['sentimen'] = classify_series(df['teks_bersih'])
"""

from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger(__name__)

# Import kata negatif tambahan dari dataset keluhan
try:
    from nlp_engine.data.sinonim_keluhan import KATA_NEGATIF_TAMBAHAN as _NEG_TAMBAHAN
except ImportError:
    _NEG_TAMBAHAN = {}

# ---------------------------------------------------------------------------
# Kamus kata sentimen domain TransJakarta
# Nilai positif = kata positif, negatif = kata negatif.
# Skala bebas; hanya tanda (+/-) yang menentukan label akhir.
# ---------------------------------------------------------------------------

POSITIVE_WORDS: dict[str, int] = {
    # Pujian umum
    "bagus": 2, "baik": 2, "bersih": 2, "nyaman": 2, "aman": 2,
    "cepat": 2, "tepat": 2, "punctual": 2, "lancar": 2, "teratur": 2,
    "rapi": 2, "modern": 2, "canggih": 2, "mudah": 2, "praktis": 2,
    "murah": 2, "terjangkau": 2, "hemat": 2, "puas": 2, "senang": 2,
    "suka": 2, "mantap": 2, "keren": 2, "bagus banget": 3,
    "sangat bagus": 3, "sangat nyaman": 3, "sangat cepat": 3,
    "memuaskan": 2, "membantu": 2, "berguna": 2, "bermanfaat": 2,
    "solutif": 2, "responsif": 2, "ramah": 2, "sopan": 2,
    "profesional": 2, "andal": 2, "handal": 2, "terpercaya": 2,
    "terimakasih": 1, "terima kasih": 1, "makasih": 1, "thanks": 1,
    "rekomendasi": 1, "recommended": 1, "👍": 1, "✅": 1,
    "apresiasi": 2, "membantu": 2, "responsif": 2, "efisien": 2,
    "efektif": 2, "lancar": 2, "ramah": 2,
    # Domain TransJakarta positif
    "on time": 3, "tepat waktu": 3, "tidak terlambat": 2,
    "armada banyak": 2, "banyak armada": 2, "halte bersih": 2,
    "ac dingin": 2, "pendingin": 1, "fasilitas bagus": 2,
    "petugas ramah": 2, "petugas membantu": 2,
}

NEGATIVE_WORDS: dict[str, int] = {
    # Keluhan umum
    "buruk": -2, "jelek": -2, "kotor": -2, "rusak": -2,
    "lambat": -2, "telat": -2, "terlambat": -3, "delay": -2,
    "macet": -2, "padat": -2, "penuh": -2, "sesak": -2,
    "desak": -2, "berdesakan": -3, "penuh sesak": -3,
    "tidak nyaman": -2, "kurang nyaman": -2,
    "tidak aman": -3, "bahaya": -3, "berbahaya": -3,
    "mahal": -2, "tidak terjangkau": -2,
    "kecewa": -3, "kesal": -2, "marah": -3, "gondok": -2,
    "benci": -3, "kapok": -2, "jijik": -2,
    "menyebalkan": -2, "menyebalkan": -2, "nyebelin": -2,
    "parah": -2, "sangat parah": -3,
    "tidak beres": -2, "berantakan": -2, "kacau": -2,
    "bising": -1, "panas": -1, "pengap": -2,
    "nunggu lama": -2, "menunggu lama": -2, "lama banget": -2,
    "tidak datang": -3, "tidak ada bus": -3, "kosong": -1,
    "batal": -2, "dibatalkan": -2,
    "gangguan": -2, "mogok": -3, "mati": -2, "breakdown": -3,
    # Insiden & kondisi jalan (data nyata 2013-2014 & 2026)
    "kecelakaan": -3, "kecelakaan2": -3, "tabrakan": -3,
    "tertabrak": -3, "menabrak": -3, "terbakar": -3, "kebakaran": -3,
    "banjir": -2, "bocor": -2, "longsor": -2, "tumbang": -2,
    "pohon tumbang": -3, "kendaraan": 0, "meninggal": -3,
    "korban": -2, "luka": -2, "kerusuhan": -3, "kriminal": -2,
    "pencurian": -2, "macet2": -2, "kemacetan": -2, "lalin": 0,
    "rawan": -1, "dilarang": -1, "pelanggaran": -2, "tilang": -1,
    "terhambat": -2, "tertutup": -2, "ditutup": -2, "pengalihan": -1,
    "dialihkan": -1, "molor": -2, "lambat": -2, "delay": -2,
    "mengeluh": -2, "keluhan": -2, "kritik": -2, "protes": -2,
    "mahal2": -2, "biaya": 0, "tarif": 0,
    # Domain TransJakarta negatif
    "halte kotor": -2, "halte rusak": -2, "ac mati": -2,
    "tidak ontime": -3, "tidak tepat waktu": -3,
    "petugas tidak ramah": -3, "tidak profesional": -2,
    "overcrowded": -3, "overload": -2,
    "telat banget": -3,
    "😡": -2, "😤": -2, "🤬": -3, "👎": -2,
    # Negasi — akan ditangani oleh fungsi classify
    "tidak": 0, "bukan": 0, "jangan": 0, "belum": 0,
    # Tambahan dari dataset sinonim keluhan
    **_NEG_TAMBAHAN,
}

# Kata negasi yang membalik skor kata berikutnya
NEGATION_WORDS = {"tidak", "bukan", "jangan", "belum", "tak", "nggak", "ga", "gak"}


# ---------------------------------------------------------------------------
# Fungsi klasifikasi
# ---------------------------------------------------------------------------

def _score_text(text: str) -> int:
    """Hitung skor sentimen numerik dari teks.

    Strategi:
    1. Pecah teks menjadi token.
    2. Cek bigram (dua kata) dulu, lalu unigram.
    3. Tangani negasi: kata setelah negasi skornya dibalik.
    """
    if not text:
        return 0

    tokens = text.lower().split()
    score = 0
    i = 0
    negated = False

    while i < len(tokens):
        # Coba bigram terlebih dahulu
        if i + 1 < len(tokens):
            bigram = tokens[i] + " " + tokens[i + 1]
            if bigram in POSITIVE_WORDS:
                val = POSITIVE_WORDS[bigram]
                score += -val if negated else val
                negated = False
                i += 2
                continue
            if bigram in NEGATIVE_WORDS:
                val = NEGATIVE_WORDS[bigram]
                score += -val if negated else val
                negated = False
                i += 2
                continue

        # Unigram
        word = tokens[i]
        if word in NEGATION_WORDS:
            negated = True
        elif word in POSITIVE_WORDS:
            val = POSITIVE_WORDS[word]
            score += -val if negated else val
            negated = False
        elif word in NEGATIVE_WORDS:
            val = NEGATIVE_WORDS[word]
            score += -val if negated else val
            negated = False
        else:
            # Reset negasi bila ada kata netral di antara negasi dan kata sentimen
            # (hanya 1 kata buffer)
            if negated:
                negated = False

        i += 1

    return score


def classify(text: str) -> str:
    """Klasifikasikan satu teks tweet menjadi 'positif', 'negatif', atau 'netral'.

    Parameters
    ----------
    text:
        Teks tweet yang sudah dibersihkan (lowercase, tanpa mention/URL).

    Returns
    -------
    'positif' | 'negatif' | 'netral'
    """
    score = _score_text(text)
    if score > 0:
        return "positif"
    if score < 0:
        return "negatif"
    return "netral"


def classify_with_score(text: str) -> dict[str, object]:
    """Kembalikan label sentimen beserta skor numeriknya.

    Berguna untuk debugging dan analisis kegagalan.
    """
    score = _score_text(text)
    return {
        "sentimen": "positif" if score > 0 else ("negatif" if score < 0 else "netral"),
        "skor": score,
    }


def classify_series(series: pd.Series) -> pd.Series:
    """Terapkan classify() ke pandas Series.

    Returns
    -------
    Series berisi label 'positif' / 'negatif' / 'netral'.
    """
    return series.fillna("").apply(classify)


def sentiment_distribution(series: pd.Series) -> dict[str, int]:
    """Hitung distribusi sentimen dari Series label.

    Parameters
    ----------
    series:
        Series berisi label sentimen ('positif'/'negatif'/'netral').

    Returns
    -------
    dict: {'positif': n, 'negatif': n, 'netral': n}
    """
    counts = series.value_counts().to_dict()
    return {
        "positif": counts.get("positif", 0),
        "negatif": counts.get("negatif", 0),
        "netral": counts.get("netral", 0),
    }
