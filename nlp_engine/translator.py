"""Translator — Phase 7: Translator.

Mengubah ParseResult menjadi query SQL parameterized.

TIDAK ADA string concatenation dengan nilai dari pengguna.
Semua nilai dinamis dilewatkan sebagai parameter (?) agar aman dari SQL injection.

Mendukung:
  Dasar  : SELECT, COUNT, WHERE satu kondisi, ORDER BY, LIMIT
  Menengah: filter tanggal, sentimen, tagar, akun, pertanyaan TOP
  Lanjut  : OR antar sentimen, NOT, GROUP BY per hari, AVG, MAX,
            perbandingan angka, rentang tanggal
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from nlp_engine.parser import ParseResult
from nlp_engine.grammar import URUTAN_MAP

logger = logging.getLogger(__name__)

# Kolom yang diizinkan untuk ORDER BY (whitelist keamanan)
_ALLOWED_ORDER_COLS = {
    "tanggal", "jumlah_like", "jumlah_retweet", "jumlah_balasan", "id"
}

# Batas default dan maksimum
_DEFAULT_LIMIT = 10
_MAX_LIMIT = 100


@dataclass
class TranslateResult:
    """Hasil Translator: SQL + parameter + metadata."""
    sql: str = ""
    params: tuple = ()
    intent: str = ""
    status: str = "ok"          # 'ok' | 'error'
    pesan: str = ""             # pesan error bila status='error'
    # Untuk keperluan evaluator dan debugging
    pertanyaan_asli: str = ""

    def __repr__(self) -> str:
        return f"TranslateResult(sql={self.sql!r}, params={self.params!r})"


class Translator:
    """Menerjemahkan ParseResult → TranslateResult (SQL + params)."""

    def translate(self, pr: ParseResult) -> TranslateResult:
        """Terjemahkan ParseResult menjadi SQL parameterized."""
        result = TranslateResult(
            intent=pr.intent or "",
            pertanyaan_asli=pr.pertanyaan_asli,
        )

        # Jika Parser sudah mendeteksi masalah, teruskan pesannya
        if pr.status != "ok":
            result.status = "error"
            result.pesan = pr.pesan_klarifikasi
            return result

        try:
            if pr.intent == "HITUNG":
                result = self._build_hitung(pr)
            elif pr.intent == "TAMPIL":
                result = self._build_tampil(pr)
            elif pr.intent == "TOP":
                result = self._build_top(pr)
            elif pr.intent == "GROUP":
                result = self._build_group(pr)
            else:
                result.status = "error"
                result.pesan = "Intent tidak dikenali oleh Translator."
        except Exception as exc:
            logger.exception("Translator error: %s", exc)
            result.status = "error"
            result.pesan = f"Terjadi kesalahan saat membangun query: {exc}"

        result.pertanyaan_asli = pr.pertanyaan_asli
        return result

    # ------------------------------------------------------------------
    # Builder per intent
    # ------------------------------------------------------------------

    def _build_hitung(self, pr: ParseResult) -> TranslateResult:
        """Bangun query COUNT(*) atau AVG/MAX/MIN."""
        conditions, params = self._build_conditions(pr)
        where = self._where_clause(conditions)

        # Fungsi agregat (AVG, MAX, MIN)
        if pr.agregat and pr.kolom_agregat:
            _VALID_AGG_COLS = {"jumlah_like", "jumlah_retweet", "jumlah_balasan"}
            if pr.kolom_agregat in _VALID_AGG_COLS:
                sql = (
                    f"SELECT ROUND({pr.agregat}({pr.kolom_agregat}), 2) AS hasil "
                    f"FROM tweets{where}"
                )
                return TranslateResult(sql=sql, params=tuple(params), intent="HITUNG")

        sql = f"SELECT COUNT(*) AS jumlah FROM tweets{where}"
        return TranslateResult(sql=sql, params=tuple(params), intent="HITUNG")

    def _build_tampil(self, pr: ParseResult) -> TranslateResult:
        """Bangun query SELECT kolom lengkap, opsional DISTINCT."""
        conditions, params = self._build_conditions(pr)
        where = self._where_clause(conditions)

        order = self._order_clause(pr)
        limit = max(1, min(pr.batas or _DEFAULT_LIMIT, _MAX_LIMIT))
        params.append(limit)

        distinct_kw = "DISTINCT " if getattr(pr, "distinct", False) else ""
        sql = (
            f"SELECT {distinct_kw}id, tanggal, akun, teks, jumlah_like, "
            "jumlah_retweet, jumlah_balasan, sentimen "
            f"FROM tweets{where}{order} LIMIT ?"
        )
        return TranslateResult(sql=sql, params=tuple(params), intent="TAMPIL")

    def _build_top(self, pr: ParseResult) -> TranslateResult:
        """Bangun query TOP (tagar atau akun paling sering)."""
        kolom = pr.kolom_top or "tagar"
        limit = max(1, min(pr.batas or _DEFAULT_LIMIT, _MAX_LIMIT))

        if kolom == "tagar":
            # JOIN tweets ↔ tagar agar bisa filter sentimen/waktu jika ada
            conditions, params = self._build_conditions(pr, table_prefix="t")
            where = self._where_clause(conditions)
            params.append(limit)

            sql = (
                "SELECT tg.tagar, COUNT(*) AS jumlah "
                "FROM tagar tg "
                f"JOIN tweets t ON tg.id_tweet = t.id"
                f"{where} "
                "GROUP BY tg.tagar "
                "ORDER BY jumlah DESC "
                "LIMIT ?"
            )
        else:
            # kolom == 'akun'
            conditions, params = self._build_conditions(pr)
            where = self._where_clause(conditions)
            params.append(limit)

            sql = (
                "SELECT akun, COUNT(*) AS jumlah_tweet "
                "FROM tweets"
                f"{where} "
                "GROUP BY akun "
                "ORDER BY jumlah_tweet DESC "
                "LIMIT ?"
            )

        return TranslateResult(sql=sql, params=tuple(params), intent="TOP")

    def _build_group(self, pr: ParseResult) -> TranslateResult:
        """Bangun query GROUP BY dengan COUNT(*) per kolom.

        Kolom yang didukung: sentimen, tanggal, akun, pivot_sentimen.
        Filter opsional (waktu, sentimen, topik) tetap diterapkan via WHERE.
        """
        kolom = pr.kolom_group or "sentimen"

        # Pivot sentimen: GROUP BY tanggal, sentimen — perbandingan per hari
        if kolom == "pivot_sentimen":
            conditions, params = self._build_conditions(pr)
            where = self._where_clause(conditions)
            limit = max(1, min(pr.batas or 30, _MAX_LIMIT))
            params.append(limit)

            # Sub-query: ambil N tanggal teratas dulu, lalu pivot
            sql = (
                "SELECT tanggal, sentimen, COUNT(*) AS jumlah "
                f"FROM tweets{where} "
                "GROUP BY tanggal, sentimen "
                "ORDER BY tanggal DESC "
                "LIMIT ?"
            )
            return TranslateResult(sql=sql, params=tuple(params), intent="GROUP")

        # Whitelist kolom GROUP BY biasa
        _ALLOWED_GROUP_COLS = {"sentimen", "tanggal", "akun"}
        if kolom not in _ALLOWED_GROUP_COLS:
            kolom = "sentimen"

        conditions, params = self._build_conditions(pr)
        where = self._where_clause(conditions)
        params.append(_DEFAULT_LIMIT)

        sql = (
            f"SELECT {kolom}, COUNT(*) AS jumlah "
            f"FROM tweets{where} "
            f"GROUP BY {kolom} "
            f"ORDER BY jumlah DESC "
            f"LIMIT ?"
        )
        return TranslateResult(sql=sql, params=tuple(params), intent="GROUP")

    # ------------------------------------------------------------------
    # Pembangun kondisi WHERE
    # ------------------------------------------------------------------

    def _build_conditions(
        self,
        pr: ParseResult,
        table_prefix: str = "",
    ) -> tuple[list[str], list]:
        """Bangun daftar kondisi SQL dan parameter yang sesuai.

        Parameters
        ----------
        table_prefix : alias tabel, misalnya 't' → 't.sentimen = ?'
        """
        pfx = f"{table_prefix}." if table_prefix else ""
        conditions: list[str] = []
        params: list = []

        # 1. Filter topik (teks LIKE ?)
        # Setiap elemen topik bisa berupa str tunggal atau list[str] (grup sinonim).
        # Grup sinonim di-OR-kan: (teks LIKE ? OR teks LIKE ? ...)
        for topik in pr.topik:
            if isinstance(topik, list):
                # Grup sinonim → OR condition dalam tanda kurung
                placeholders_or = " OR ".join([f"{pfx}teks LIKE ?" for _ in topik])
                conditions.append(f"({placeholders_or})")
                for kw in topik:
                    params.append(f"%{kw}%")
            else:
                conditions.append(f"{pfx}teks LIKE ?")
                params.append(f"%{topik}%")

        # 2. Filter sentimen
        # Tangani OR antar sentimen (tingkat Lanjut)
        # Tangani NOT sentimen
        has_not = "NOT" in pr.logika
        sentimen_list = pr.sentimen

        if sentimen_list:
            if has_not and len(sentimen_list) == 1:
                # "bukan keluhan" → NOT negatif
                conditions.append(f"{pfx}sentimen != ?")
                params.append(sentimen_list[0])
            elif len(sentimen_list) == 1:
                conditions.append(f"{pfx}sentimen = ?")
                params.append(sentimen_list[0])
            else:
                # "positif atau netral" → OR
                placeholders = ", ".join(["?"] * len(sentimen_list))
                conditions.append(f"{pfx}sentimen IN ({placeholders})")
                params.extend(sentimen_list)

        # 3. Filter waktu
        waktu = pr.waktu
        if waktu.get("tipe") and waktu.get("mulai"):
            if waktu["mulai"] == waktu["selesai"]:
                conditions.append(f"{pfx}tanggal = ?")
                params.append(waktu["mulai"])
            else:
                conditions.append(f"{pfx}tanggal >= ?")
                params.append(waktu["mulai"])
                conditions.append(f"{pfx}tanggal <= ?")
                params.append(waktu["selesai"])

        # 4. Filter akun (case-insensitive: DB menyimpan @PT_Transjakarta, user ketik pt_transjakarta)
        for akun in pr.akun:
            conditions.append(f"LOWER({pfx}akun) = ?")
            params.append(akun.lower())

        # 5. Filter tagar (via subquery EXISTS)
        for tag in pr.tagar:
            conditions.append(
                f"EXISTS (SELECT 1 FROM tagar tg2 "
                f"WHERE tg2.id_tweet = {pfx}id AND tg2.tagar = ?)"
            )
            params.append(tag.lower())

        # 6. Komparasi numerik (lebih dari X, kurang dari X)
        _OP_MAP = {"GT": ">", "LT": "<", "GTE": ">=", "LTE": "<="}
        _SAFE_KOMPAR_COLS = {"jumlah_like", "jumlah_retweet", "jumlah_balasan"}
        for kompar in getattr(pr, "komparasi", []):
            op_sql = _OP_MAP.get(kompar.get("op", ""), None)
            kolom_k = kompar.get("kolom", "")
            nilai_k = kompar.get("nilai")
            if op_sql and kolom_k in _SAFE_KOMPAR_COLS and nilai_k is not None:
                conditions.append(f"{pfx}{kolom_k} {op_sql} ?")
                params.append(nilai_k)

        return conditions, params

    # ------------------------------------------------------------------
    # Klausa SQL helper
    # ------------------------------------------------------------------

    @staticmethod
    def _where_clause(conditions: list[str]) -> str:
        if not conditions:
            return ""
        return " WHERE " + " AND ".join(conditions)

    @staticmethod
    def _order_clause(pr: ParseResult) -> str:
        if not pr.urutan:
            return ""
        mapped = URUTAN_MAP.get(pr.urutan)
        if not mapped:
            return ""
        col, direction = mapped
        if col not in _ALLOWED_ORDER_COLS:
            return ""
        return f" ORDER BY {col} {direction}"


# ---------------------------------------------------------------------------
# Fungsi praktis
# ---------------------------------------------------------------------------

def translate(pr: ParseResult) -> TranslateResult:
    """Fungsi praktis: terjemahkan langsung dari ParseResult."""
    return Translator().translate(pr)
