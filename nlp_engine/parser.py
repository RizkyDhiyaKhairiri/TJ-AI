"""Parser — Phase 6: Parser.

Menerima ScanResult dari Scanner dan menghasilkan ParseResult:
struktur terorganisasi berisi intent + semua slot yang dikenali.

Intent yang didukung: HITUNG, TAMPIL, TOP.
Slot: intent, topik, sentimen, waktu, akun, tagar, urutan, batas,
      operator kondisi.

Penanganan:
- Pertanyaan tidak dikenal → status 'unknown' + pesan klarifikasi.
- Slot wajib yang belum tersedia → status 'ambiguous' + pertanyaan
  klarifikasi yang spesifik.
- Sinonim & variasi frasa → ditangani Scanner + grammar.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from nlp_engine.scanner import ScanResult, scan
from nlp_engine.tokenizer import TokenType
from nlp_engine.grammar import REQUIRED_SLOTS, INTENT_VALUE_MAP, URUTAN_MAP
from nlp_engine.semantic_analyzer import (
    extract_topik, extract_limit, extract_sentimen,
    extract_urutan, extract_logika, extract_waktu, is_ambiguous,
    extract_agregat, extract_kolom_agregat, extract_komparasi,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Struktur hasil parsing
# ---------------------------------------------------------------------------

@dataclass
class ParseResult:
    """Struktur terorganisasi hasil parsing pertanyaan pengguna."""
    intent: str | None = None                 # 'HITUNG' | 'TAMPIL' | 'TOP' | 'GROUP'
    topik: list[str] = field(default_factory=list)     # keyword LIKE
    sentimen: list[str] = field(default_factory=list)   # filter sentimen
    waktu: dict = field(default_factory=dict)           # {tipe, mulai, selesai}
    akun: list[str] = field(default_factory=list)       # filter akun
    tagar: list[str] = field(default_factory=list)      # filter tagar
    urutan: str | None = None                # normalized urutan
    batas: int = 10                          # LIMIT
    logika: list[str] = field(default_factory=list)    # ['AND','OR','NOT']
    status: str = "ok"                       # 'ok'|'ambiguous'|'unknown'|'error'
    pesan_klarifikasi: str = ""              # pertanyaan balik ke pengguna
    pertanyaan_asli: str = ""                # untuk konteks jawaban

    # Slot tambahan untuk TOP
    kolom_top: str | None = None             # 'tagar' | 'akun' untuk intent TOP

    # Slot tambahan untuk GROUP
    kolom_group: str | None = None           # 'sentimen' | 'tanggal' | 'akun'

    # Agregat (AVG, MAX, MIN)
    agregat: str | None = None               # 'AVG' | 'MAX' | 'MIN' | None
    kolom_agregat: str | None = None         # kolom target agregat

    # Komparasi numerik (lebih dari X, kurang dari X)
    komparasi: list[dict] = field(default_factory=list)  # [{op, kolom, nilai}]

    # Deduplikasi
    distinct: bool = False                   # pakai SELECT DISTINCT

    def __repr__(self) -> str:
        return (
            f"ParseResult(intent={self.intent!r}, topik={self.topik!r}, "
            f"sentimen={self.sentimen!r}, waktu={self.waktu.get('tipe')!r}, "
            f"urutan={self.urutan!r}, batas={self.batas}, "
            f"logika={self.logika!r}, agregat={self.agregat!r}, "
            f"komparasi={self.komparasi!r}, status={self.status!r})"
        )


# ---------------------------------------------------------------------------
# Parser utama
# ---------------------------------------------------------------------------

class Parser:
    """Parser TJ-AI: tokens Scanner → ParseResult."""

    def parse(self, text: str) -> ParseResult:
        """Parse pertanyaan pengguna menjadi ParseResult."""
        result = ParseResult(pertanyaan_asli=text)
        self._top_kolom_hint: str | None = None   # diisi oleh _detect_intent
        self._group_col_hint: str | None = None   # diisi oleh _detect_intent ("per hari" dll.)

        # --- 0. Input kosong -------------------------------------------
        if not text or not text.strip():
            result.status = "unknown"
            result.pesan_klarifikasi = (
                "Pertanyaan kosong. Silakan ajukan pertanyaan tentang "
                "data tweet TransJakarta, misalnya: "
                "'Berapa jumlah tweet tentang TransJakarta?'"
            )
            return result

        # --- 1. Scanner --------------------------------------------------
        sr: ScanResult = scan(text)
        tokens = sr.tokens

        # --- 2. Intent ---------------------------------------------------
        intent = self._detect_intent(tokens)
        result.intent = intent

        # --- 3. Slot: angka, sentimen, urutan ----------------------------
        result.batas = extract_limit(tokens)
        result.sentimen = extract_sentimen(tokens)
        result.urutan = extract_urutan(tokens)
        result.logika = extract_logika(tokens)
        result.topik = extract_topik(tokens)
        result.waktu = extract_waktu(tokens)

        # Agregat (AVG, MAX, MIN)
        result.agregat = extract_agregat(tokens)
        if result.agregat:
            result.kolom_agregat = extract_kolom_agregat(tokens)

        # Komparasi numerik (lebih dari X)
        result.komparasi = extract_komparasi(tokens)

        # Deduplikasi — "unik", "tanpa duplikasi", "tidak duplikat"
        _DEDUP_WORDS = {"unik", "duplikat", "duplikasi", "distinct", "berbeda"}
        result.distinct = any(
            t.normalized in _DEDUP_WORDS
            for t in tokens
            if t.type in (TokenType.KATA, TokenType.UNKNOWN)
        )

        # Semua data dalam DB sudah tentang TransJakarta, sehingga filter
        # "transjakarta" tidak mempersempit hasil secara bermakna kecuali
        # digabung dengan filter lain (sentimen, waktu, topik spesifik).
        # Khusus intent HITUNG murni "tentang TransJakarta" (tanpa sentimen
        # dan tanpa topik lain), hapus filter agar hasilnya = jumlah semua tweet.
        if (
            intent in ("HITUNG", "GROUP")
            and result.topik == ["transjakarta"]
            and not result.sentimen
            and not result.waktu.get("tipe")
        ):
            result.topik = []

        # --- 4. Slot: akun & tagar (dari Scanner) -------------------------
        result.akun = sr.akun
        result.tagar = sr.tagar

        # --- 5. Intent TOP: tentukan kolom --------------------------------
        if intent == "TOP":
            result.kolom_top = self._detect_kolom_top(tokens)

        # --- 5b. Intent GROUP: tentukan kolom GROUP BY -------------------
        if intent == "GROUP":
            result.kolom_group = self._detect_kolom_group(tokens)

        # --- 5c. Agregat → paksa intent HITUNG ---------------------------
        # "rata-rata like" / "berapa rata-rata retweet" → HITUNG+AVG
        if result.agregat and intent not in ("HITUNG",):
            intent = "HITUNG"
            result.intent = "HITUNG"

        # --- 6. Normalisasi urutan untuk HITUNG (tidak perlu ORDER BY) ---
        if intent == "HITUNG":
            result.urutan = None

        # --- 7. Validasi status -------------------------------------------
        if intent is None:
            # Tidak ada kata kunci intent sama sekali
            if is_ambiguous(tokens, None):
                result.status = "unknown"
                result.pesan_klarifikasi = (
                    "Maaf, saya tidak mengenali pertanyaan tersebut. "
                    "Saya dapat membantu menghitung atau menampilkan tweet "
                    "tentang TransJakarta. Contoh: 'Tampilkan 5 tweet negatif "
                    "dengan like terbanyak.'"
                )
            else:
                # Ada kata kunci tapi tanpa intent — minta perjelas
                result.status = "ambiguous"
                result.pesan_klarifikasi = (
                    "Apakah Anda ingin menghitung jumlah atau menampilkan "
                    "daftar tweet? Silakan gunakan kata seperti 'berapa', "
                    "'hitung', atau 'tampilkan'."
                )
            return result

        # --- 8. Slot wajib per intent ------------------------------------
        missing = self._check_required_slots(intent, result)
        if missing:
            result.status = "ambiguous"
            result.pesan_klarifikasi = self._build_klarifikasi(intent, missing)
            return result

        # --- 9. Batas wajar -----------------------------------------------
        if result.batas and (result.batas < 1 or result.batas > 100):
            result.batas = max(1, min(100, result.batas))

        result.status = "ok"
        return result

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _detect_intent(self, tokens) -> str | None:
        """Deteksi intent dari token KATA_KUNCI_INTENT & pola TOP/GROUP."""
        has_intent_token = False
        intent_value: str | None = None
        has_kolom = False
        has_group_by_col = False
        # Lacak apakah ada multiword TOP dengan kolom eksplisit
        top_kolom_from_multiword: str | None = None

        for t in tokens:
            if t.type == TokenType.KATA_KUNCI_INTENT:
                has_intent_token = True
                norm = t.normalized
                # Multiword "tagar terpopuler" / "akun teratas" dll.
                if norm in ("TOP_tagar", "TOP_akun"):
                    top_kolom_from_multiword = norm.split("_")[1]
                    intent_value = "TOP"
                elif intent_value is None:
                    intent_value = INTENT_VALUE_MAP.get(norm)
                elif intent_value == "TAMPIL" and norm == "TOP":
                    intent_value = "TOP"
            elif t.type == TokenType.KATA_KUNCI_KOLOM:
                if t.normalized in ("tagar", "akun"):
                    has_kolom = True
                if t.normalized in ("group_by_sentimen", "group_by_tanggal", "group_by_akun", "group_by_pivot"):
                    has_group_by_col = True

        # Simpan hint kolom TOP dari multiword untuk dipakai _detect_kolom_top
        self._top_kolom_hint = top_kolom_from_multiword

        # "berdasarkan X" / "per hari" tanpa intent eksplisit → GROUP
        # Juga bila ada intent HITUNG ("berapa tweet per hari"): GROUP menang
        # karena pertanyaan meminta rincian per kelompok, bukan satu angka.
        if has_group_by_col:
            return "GROUP"

        # "tagar apa yang paling sering" / "tagar terpopuler" → TOP
        if has_kolom and not has_intent_token:
            return "TOP"

        # Pola "siapa/akun yang paling banyak mengeluhkan/membahas" → TOP akun
        # Kata URUTAN "paling banyak" + kata bermakna akun/aktivitas → TOP
        has_paling_banyak_urutan = any(
            t.type == TokenType.KATA_KUNCI_URUTAN and t.normalized in ("DESC_jumlah_like",)
            for t in tokens
        )
        has_akun_ref = any(
            t.normalized in ("akun", "siapa", "pengguna", "user")
            for t in tokens
            if t.type in (TokenType.KATA_KUNCI_KOLOM, TokenType.KATA)
        )
        if has_paling_banyak_urutan and has_akun_ref and not has_intent_token:
            self._top_kolom_hint = "akun"
            return "TOP"

        # Jika sudah ditetapkan TOP dari multiword, kembalikan langsung
        if intent_value == "TOP" and top_kolom_from_multiword:
            return "TOP"

        # Intent token 'TOP' eksplisit menang
        for t in tokens:
            if t.type == TokenType.KATA_KUNCI_INTENT and t.normalized == "TOP":
                return "TOP"

        # Intent token 'GROUP' eksplisit
        for t in tokens:
            if t.type == TokenType.KATA_KUNCI_INTENT and t.normalized == "GROUP":
                return "GROUP"

        # Pola "per hari / setiap hari / per bulan" → GROUP BY tanggal
        # "berapa tweet per hari 7 hari terakhir" harus GROUP, bukan HITUNG
        raw_q = " ".join(t.value.lower() for t in tokens)
        _PER_HARI_PAT = ("per hari", "setiap hari", "per bulan", "setiap bulan",
                         "tiap hari", "tiap bulan", "per minggu", "tiap minggu")
        if any(p in raw_q for p in _PER_HARI_PAT):
            self._group_col_hint = "tanggal"
            return "GROUP"

        if intent_value:
            return intent_value
        if has_intent_token:
            return "TAMPIL"

        # --- Fallback cerdas: ada slot bermakna tanpa intent eksplisit → TAMPIL ---
        # Menutup kasus "tweet tentang halte", "tweet yang tidak positif", dll.
        # Hanya sentimen, tagar, akun, atau topik domain yang memicu fallback.
        # Token waktu/logika/urutan saja tidak cukup (mis. "cuaca hari ini?").
        meaningful_types = {
            TokenType.KATA_KUNCI_FILTER,
            TokenType.TAGAR,
            TokenType.AKUN,
        }
        has_meaningful = any(t.type in meaningful_types for t in tokens)
        # Ada topik domain (mis. "halte") juga counts
        from nlp_engine.grammar import TOPIK_KEYWORDS
        has_topik = any(
            TOPIK_KEYWORDS.get(t.normalized) or
            (t.type == TokenType.KATA_KUNCI_KOLOM and TOPIK_KEYWORDS.get(t.value.lower()))
            for t in tokens
            if t.type in (TokenType.KATA, TokenType.KATA_KUNCI_KOLOM)
        )
        if has_meaningful or has_topik:
            return "TAMPIL"

        # Komparasi angka tanpa intent eksplisit → TAMPIL (mis. "retweet kurang dari 50")
        from nlp_engine.semantic_analyzer import extract_komparasi
        if extract_komparasi(tokens):
            return "TAMPIL"

        return None

    def _detect_kolom_top(self, tokens) -> str:
        """Tentukan kolom untuk intent TOP ('tagar' atau 'akun')."""
        # Gunakan hint dari multiword "tagar terpopuler" / "akun teratas"
        if self._top_kolom_hint:
            return self._top_kolom_hint
        for t in tokens:
            if t.type == TokenType.KATA_KUNCI_KOLOM and t.normalized in ("tagar", "akun"):
                return t.normalized
        return "tagar"  # default TOP → tagar teratas

    def _detect_kolom_group(self, tokens) -> str:
        """Tentukan kolom GROUP BY dari token.

        Prioritas: frasa multiword "berdasarkan X"/"per X" lebih spesifik,
        lalu cari kata kunci kolom tunggal seperti 'sentimen', 'tanggal', 'akun'.
        Default ke 'sentimen' bila tidak ditemukan.
        """
        # Hint dari "per hari" / "setiap hari" (diset oleh _detect_intent)
        if getattr(self, "_group_col_hint", None):
            return self._group_col_hint

        # Frasa multiword dari scanner (mis. "berdasarkan tanggal")
        for t in tokens:
            if t.type == TokenType.KATA_KUNCI_KOLOM:
                if t.normalized == "group_by_pivot":
                    return "pivot_sentimen"
                if t.normalized == "group_by_sentimen":
                    return "sentimen"
                if t.normalized == "group_by_tanggal":
                    return "tanggal"
                if t.normalized == "group_by_akun":
                    return "akun"

        # Fallback: cari kata kunci kolom tunggal yang relevan
        for t in tokens:
            if t.type == TokenType.KATA_KUNCI_KOLOM and t.normalized in ("sentimen", "tanggal", "akun"):
                return t.normalized
            # Kata biasa seperti "sentimen", "tanggal" mungkin jadi KATA
            if t.type == TokenType.KATA and t.normalized in ("sentimen", "tanggal", "hari", "akun"):
                return "tanggal" if t.normalized in ("tanggal", "hari") else t.normalized

        return "sentimen"  # default GROUP → per sentimen

    def _check_required_slots(self, intent: str, result: ParseResult) -> list[str]:
        """Kembalikan daftar slot wajib yang hilang."""
        missing: list[str] = []
        for slot in REQUIRED_SLOTS.get(intent, []):
            if slot == "kolom" and not result.kolom_top:
                missing.append("kolom")
            if slot == "kolom_group" and not result.kolom_group:
                missing.append("kolom_group")
        return missing

    def _build_klarifikasi(self, intent: str, missing: list[str]) -> str:
        """Susun pesan klarifikasi spesifik untuk slot yang hilang."""
        if intent == "TOP" and "kolom" in missing:
            return (
                "Untuk pertanyaan TOP, mohon perjelas kolom yang ingin "
                "dilihat: tagar teratas atau akun yang paling sering "
                "membahas TransJakarta?"
            )
        if intent == "GROUP" and "kolom_group" in missing:
            return (
                "Kelompokkan berdasarkan apa? Contoh: "
                "'kelompokkan berdasarkan sentimen', "
                "'distribusi per tanggal', atau "
                "'sebaran per akun'."
            )
        return "Pertanyaan belum lengkap. Mohon perjelas maksud Anda."


# ---------------------------------------------------------------------------
# Fungsi praktis
# ---------------------------------------------------------------------------

def parse(text: str) -> ParseResult:
    """Fungsi praktis: parse langsung dari teks pertanyaan."""
    return Parser().parse(text)
