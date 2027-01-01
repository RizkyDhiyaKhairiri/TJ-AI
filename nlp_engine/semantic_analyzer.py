"""Analisis semantik — Phase 6: Parser.

Mengambil ScanResult dari Scanner dan mengekstrak makna:
- topik (kata kunci domain untuk LIKE)
- batas angka (LIMIT)
- slot waktu (tanggal/rentang)
- operator logika (AND/OR/NOT)
- komparasi numerik (lebih dari, kurang dari)
- agregat (AVG, MAX, MIN)
- apakah pertanyaan ambigu

Dipakai oleh parser.py sebelum pembentukan ParseResult.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from nlp_engine.tokenizer import Token, TokenType
from nlp_engine.grammar import TOPIK_KEYWORDS, BULAN_MAP


def extract_topik(tokens: list[Token]) -> list:
    """Ekstrak topik dari token KATA yang ada di kamus topik.

    Mengembalikan list keyword SQL LIKE. Setiap elemen bisa:
    - str tunggal  → satu kondisi LIKE (mis. 'halte')
    - list[str]    → grup sinonim yang di-OR-kan
                     (mis. ['telat','terlambat','keterlambatan'])

    "transjakarta" tidak dikembalikan sebagai filter karena seluruh dataset
    memang tentang TransJakarta — filter itu tidak mempersempit hasil.
    Kalau ada topik lain bersama "transjakarta" (mis. "halte transjakarta"),
    cukup kembalikan topik yang lebih spesifik.
    """
    topik = []
    seen: set[str] = set()

    def _dedup_key(kw) -> str:
        if isinstance(kw, list):
            return "|".join(sorted(kw))
        return kw

    for t in tokens:
        # KATA_KUNCI_KOLOM seperti "halte" / "koridor" juga bisa menjadi topik.
        # Untuk token KATA_KUNCI_KOLOM, periksa nilai asli (value) BUKAN normalized
        # karena normalized sudah dipetakan ke nama kolom (mis. "koridor" → "teks").
        if t.type in (TokenType.KATA, TokenType.TAGAR):
            kw = TOPIK_KEYWORDS.get(t.normalized)
        elif t.type == TokenType.KATA_KUNCI_KOLOM:
            # Periksa kata asli (lowercase) agar "koridor", "halte", dsb. ditangkap
            kw = TOPIK_KEYWORDS.get(t.value.lower())
        elif t.type == TokenType.KATA_KUNCI_FILTER:
            # Kata keluhan domain (mis. "terlambat", "mogok", "gangguan")
            # memicu filter sentimen negatif SEKALIGUS merupakan topik LIKE yang
            # bermakna. Ambil nilai topiknya agar query menyaring tweet yang
            # benar-benar membahas topik tersebut, bukan sekadar tweet negatif apa pun.
            kw = TOPIK_KEYWORDS.get(t.value.lower())
        else:
            continue
        if kw is not None:
            key = _dedup_key(kw)
            if key not in seen:
                topik.append(kw)
                seen.add(key)
    # "halte transjakarta" → cukup "halte": topik yang lebih spesifik
    # sudah mempersempit hasil, kata "transjakarta" di situ hanya pelengkap.
    if len(topik) > 1:
        topik = [kw for kw in topik if kw != "transjakarta"] or topik
    return topik


def extract_limit(tokens: list[Token], default: int = 10) -> int:
    """Ambil batas jumlah dari token ANGKA.

    Strategi: angka yang valid sebagai LIMIT adalah angka yang:
    - Nilainya ≤ 100 (angka yang masuk akal sebagai LIMIT)
    - BUKAN angka 4 digit (tahun sudah jadi KATA_KUNCI_WAKTU oleh Scanner)
    - Tidak langsung mengikuti token KATA_KUNCI_KOLOM berisi kata topik domain
      (mis. "koridor 1" — angka "1" adalah nomor koridor, bukan LIMIT)

    Ambil angka pertama yang lolos kriteria tersebut.
    """
    # Kolom yang bisa diikuti angka bermakna bukan LIMIT
    _TOPIK_KOLOM = {"teks", "koridor"}  # normalized KATA_KUNCI_KOLOM yang bisa diikuti angka topik

    prev_was_topik_kolom = False
    for t in tokens:
        if t.type == TokenType.KATA_KUNCI_KOLOM and t.normalized in _TOPIK_KOLOM:
            prev_was_topik_kolom = True
            continue
        if t.type == TokenType.ANGKA:
            if prev_was_topik_kolom:
                # Angka ini adalah bagian dari topik (mis. "koridor 1") — lewati
                prev_was_topik_kolom = False
                continue
            try:
                val = int(t.normalized)
                if 1 <= val <= 100:
                    return val
            except ValueError:
                pass
        else:
            prev_was_topik_kolom = False

    return default


def extract_sentimen(tokens: list[Token]) -> list[str]:
    """Kumpulkan semua nilai filter sentimen yang ditemukan."""
    return [t.normalized for t in tokens if t.type == TokenType.KATA_KUNCI_FILTER]


def extract_urutan(tokens: list[Token]) -> str | None:
    """Ambil nilai urutan pertama (normalized) dari token KATA_KUNCI_URUTAN."""
    for t in tokens:
        if t.type == TokenType.KATA_KUNCI_URUTAN:
            return t.normalized
    return None


def extract_logika(tokens: list[Token]) -> list[str]:
    """Kumpulkan semua operator logika (AND/OR/NOT)."""
    return [t.normalized for t in tokens if t.type == TokenType.KATA_KUNCI_LOGIKA]


def extract_agregat(tokens: list[Token]) -> str | None:
    """Ambil fungsi agregat pertama yang ditemukan (AVG, MAX, MIN, SUM).

    Returns 'AVG' | 'MAX' | 'MIN' | 'SUM' | None
    """
    for t in tokens:
        if t.type == TokenType.KATA_KUNCI_AGREGAT:
            return t.normalized
    return None


def extract_kolom_agregat(tokens: list[Token]) -> str | None:
    """Tentukan kolom target fungsi agregat dari konteks token.

    Strategi: cari KATA_KUNCI_AGREGAT, lalu ambil KATA_KUNCI_KOLOM terdekat sesudahnya.
    Default ke 'jumlah_like' bila tidak ditemukan kolom.
    """
    _VALID_AGREGAT_COLS = {"jumlah_like", "jumlah_retweet", "jumlah_balasan"}
    found_agregat = False
    for t in tokens:
        if t.type == TokenType.KATA_KUNCI_AGREGAT:
            found_agregat = True
            continue
        if found_agregat and t.type == TokenType.KATA_KUNCI_KOLOM:
            if t.normalized in _VALID_AGREGAT_COLS:
                return t.normalized
    # Fallback: kalau ada kolom di manapun dan ada agregat
    if found_agregat:
        for t in tokens:
            if t.type == TokenType.KATA_KUNCI_KOLOM and t.normalized in _VALID_AGREGAT_COLS:
                return t.normalized
    return "jumlah_like"  # default


def extract_komparasi(tokens: list[Token]) -> list[dict]:
    """Ekstrak kondisi komparasi numerik.

    Returns list of dicts: [{"op": "GT"|"LT"|"GTE"|"LTE", "kolom": str, "nilai": int}, ...]

    Pola yang didukung:
    1. "like lebih dari 100"            → kolom kiri, op, angka kanan
    2. "lebih dari 100 like"            → op, angka, kolom kanan
    3. "lebih dari 100 like dan 20 rt"  → op, angka, kolom, AND, angka, kolom (pola ganda singkat)
    4. "lebih dari 100 like dan lebih dari 20 retweet" → dua KATA_KUNCI_KOMPAR terpisah
    5. "likenya lebih dari 100"         → imbuhan -nya dinormalisasi → kolom kiri
    """
    _VALID_KOMPAR_COLS = {"jumlah_like", "jumlah_retweet", "jumlah_balasan"}

    # Normalisasi imbuhan -nya pada kata sebelum lookup KOLOM
    # mis. "likenya" → "like", "retweetnya" → "retweet"
    _NYA_STRIP = {
        "likenya": "jumlah_like",
        "retweetnya": "jumlah_retweet",
        "balasannya": "jumlah_balasan",
        "likesnya": "jumlah_like",
        "retweetnya": "jumlah_retweet",
    }

    def _kolom_dari_token(t: Token) -> str | None:
        """Kembalikan nama kolom dari token, atau None bila bukan kolom komparasi."""
        if t.type == TokenType.KATA_KUNCI_KOLOM and t.normalized in _VALID_KOMPAR_COLS:
            return t.normalized
        # Kata biasa dengan imbuhan -nya
        if t.type == TokenType.KATA:
            return _NYA_STRIP.get(t.normalized)
        return None

    result: list[dict] = []
    seen_pairs: set[tuple] = set()   # hindari duplikasi (op, kolom, nilai)
    i = 0
    last_op: str | None = None       # operator terakhir untuk pola ganda singkat

    while i < len(tokens):
        t = tokens[i]

        if t.type == TokenType.KATA_KUNCI_KOMPAR:
            op = t.normalized   # "GT" / "LT" / "GTE" / "LTE"
            last_op = op

            # --- Cari kolom DI KIRI komparasi (pola: "like lebih dari 100") ---
            # Batasi pencarian kiri agar tidak melewati KATA_KUNCI_LOGIKA (AND/OR)
            kolom_kiri = None
            for j in range(i - 1, max(i - 4, -1), -1):
                if tokens[j].type == TokenType.KATA_KUNCI_LOGIKA:
                    break  # jangan lewati batas AND/OR
                k = _kolom_dari_token(tokens[j])
                if k:
                    kolom_kiri = k
                    break

            # --- Cari angka DI KANAN komparasi ---
            nilai = None
            angka_pos = -1
            for j in range(i + 1, min(i + 5, len(tokens))):
                if tokens[j].type == TokenType.ANGKA:
                    try:
                        nilai = int(tokens[j].normalized)
                        angka_pos = j
                    except ValueError:
                        pass
                    break

            # --- Cari kolom DI KANAN angka (pola: "lebih dari 100 like") ---
            kolom_kanan = None
            if angka_pos >= 0:
                for j in range(angka_pos + 1, min(angka_pos + 4, len(tokens))):
                    if tokens[j].type == TokenType.KATA_KUNCI_LOGIKA:
                        break  # jangan lewati AND
                    k = _kolom_dari_token(tokens[j])
                    if k:
                        kolom_kanan = k
                        break

            kolom = kolom_kiri or kolom_kanan
            if kolom and nilai is not None:
                pair = (op, kolom, nilai)
                if pair not in seen_pairs:
                    result.append({"op": op, "kolom": kolom, "nilai": nilai})
                    seen_pairs.add(pair)

        # --- Pola ganda singkat: AND + ANGKA + KOLOM tanpa operator ulang ---
        # Contoh: "lebih dari 100 like DAN 20 retweet"
        elif (t.type == TokenType.KATA_KUNCI_LOGIKA and t.normalized == "AND"
              and last_op is not None):
            t_num = tokens[i + 1] if i + 1 < len(tokens) else None
            t_col = tokens[i + 2] if i + 2 < len(tokens) else None

            # Pastikan token berikutnya bukan operator komparasi lagi (pola 4)
            # Jika iya, biarkan iterasi berikutnya menanganinya.
            next_is_kompar = (
                t_num is not None
                and t_num.type == TokenType.KATA_KUNCI_KOMPAR
            )
            if not next_is_kompar and t_num and t_col:
                kolom_ganda = _kolom_dari_token(t_col)
                if (t_num.type == TokenType.ANGKA
                        and kolom_ganda
                        and kolom_ganda in _VALID_KOMPAR_COLS):
                    try:
                        nilai2 = int(t_num.normalized)
                        pair = (last_op, kolom_ganda, nilai2)
                        if pair not in seen_pairs:
                            result.append({"op": last_op, "kolom": kolom_ganda, "nilai": nilai2})
                            seen_pairs.add(pair)
                        i += 2  # lewati dua token yang sudah dikonsumsi
                    except ValueError:
                        pass

        i += 1
    return result


def extract_waktu(tokens: list[Token]) -> dict:
    """Ekstrak informasi waktu dan ubah menjadi rentang tanggal (mulai, selesai).

    Returns dict dengan kunci:
        tipe   : 'hari_ini' | 'kemarin' | 'minggu_ini' | 'minggu_lalu' |
                 'bulan_ini' | 'bulan_lalu' | 'tahun_ini' |
                 'tanggal' | 'bulan' | 'rentang' | None
        mulai  : str YYYY-MM-DD atau ''
        selesai: str YYYY-MM-DD atau ''
        raw    : nilai normalized dari token waktu
    """
    today = date.today()
    result: dict = {"tipe": None, "mulai": "", "selesai": "", "raw": ""}

    waktu_tokens = [t for t in tokens if t.type == TokenType.KATA_KUNCI_WAKTU]
    if not waktu_tokens:
        return result

    tipe = waktu_tokens[0].normalized
    result["raw"] = tipe
    result["tipe"] = tipe

    if tipe == "hari_ini":
        result["mulai"] = result["selesai"] = today.isoformat()

    elif tipe == "kemarin":
        kemarin = today - timedelta(days=1)
        result["mulai"] = result["selesai"] = kemarin.isoformat()

    elif tipe == "minggu_ini":
        # Senin minggu ini s.d. hari ini
        senin = today - timedelta(days=today.weekday())
        result["mulai"] = senin.isoformat()
        result["selesai"] = today.isoformat()

    elif tipe == "minggu_lalu":
        senin = today - timedelta(days=today.weekday() + 7)
        minggu = senin + timedelta(days=6)
        result["mulai"] = senin.isoformat()
        result["selesai"] = minggu.isoformat()

    elif tipe == "bulan_ini":
        result["mulai"] = today.replace(day=1).isoformat()
        result["selesai"] = today.isoformat()

    elif tipe == "bulan_lalu":
        akhir_bulan_lalu = today.replace(day=1) - timedelta(days=1)
        awal_bulan_lalu = akhir_bulan_lalu.replace(day=1)
        result["mulai"] = awal_bulan_lalu.isoformat()
        result["selesai"] = akhir_bulan_lalu.isoformat()

    elif tipe == "tahun_ini":
        result["mulai"] = today.replace(month=1, day=1).isoformat()
        result["selesai"] = today.isoformat()

    elif tipe.startswith("tahun_"):
        # Tahun spesifik, mis. "tahun_2026" dari input "2026"
        import calendar
        try:
            yr = int(tipe.split("_")[1])
            result["mulai"] = f"{yr}-01-01"
            result["selesai"] = f"{yr}-12-31"
        except (IndexError, ValueError):
            pass

    elif tipe in ("tanggal", "rentang"):
        # Coba ambil angka tanggal dari token sesudah kata waktu
        dates = _parse_explicit_dates(tokens)
        if dates:
            result["mulai"] = dates[0]
            result["selesai"] = dates[-1]

    elif tipe == "bulan":
        # Cari nama bulan di token KATA sesudah "bulan"
        for t in tokens:
            if t.type == TokenType.KATA and t.normalized in BULAN_MAP:
                nm = BULAN_MAP[t.normalized]
                yr = today.year
                import calendar
                last_day = calendar.monthrange(yr, nm)[1]
                result["mulai"] = f"{yr}-{nm:02d}-01"
                result["selesai"] = f"{yr}-{nm:02d}-{last_day:02d}"
                break

    elif tipe.startswith("n_hari_terakhir_"):
        # Rolling interval: "7 hari terakhir" → hari ini - 7 hari s.d. hari ini
        try:
            n = int(tipe.split("_")[-1])
            mulai = today - timedelta(days=n)
            result["mulai"] = mulai.isoformat()
            result["selesai"] = today.isoformat()
        except (IndexError, ValueError):
            pass

    return result


def _parse_explicit_dates(tokens: list[Token]) -> list[str]:
    """Coba parsing tanggal eksplisit dari token ANGKA.

    Format yang didukung: YYYY-MM-DD atau token angka terpisah
    (hari, bulan, tahun).
    """
    dates = []
    angka = [t.normalized for t in tokens if t.type == TokenType.ANGKA]

    for val in angka:
        # Format ISO langsung: YYYY-MM-DD (muncul dari kata tanggal)
        if re.match(r"^\d{4}-\d{2}-\d{2}$", val):
            dates.append(val)

    # Coba bangun dari token KATA yang berisi nama bulan + angka
    kata_tokens = [t.normalized for t in tokens if t.type == TokenType.KATA]
    for kata in kata_tokens:
        if kata in BULAN_MAP and angka:
            bulan_num = BULAN_MAP[kata]
            # Ambil angka pertama sebagai hari, kedua sebagai tahun bila ada
            day = int(angka[0]) if angka else 1
            yr = int(angka[1]) if len(angka) > 1 and int(angka[1]) > 1000 else date.today().year
            try:
                d = date(yr, bulan_num, day)
                dates.append(d.isoformat())
            except ValueError:
                pass

    return dates


def is_ambiguous(tokens: list[Token], intent: str | None) -> bool:
    """Periksa apakah pertanyaan ambigu (tidak ada intent atau topik)."""
    if intent is None:
        return True
    # Pertanyaan hanya berisi kata biasa tanpa kata kunci berarti
    meaningful = [
        t for t in tokens
        if t.type not in (TokenType.KATA, TokenType.TANDA_BACA, TokenType.UNKNOWN)
    ]
    return len(meaningful) == 0
