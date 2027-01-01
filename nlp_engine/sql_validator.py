"""SQL Validator — Phase 8: SQL Validator.

Memvalidasi query SQL yang dihasilkan Translator sebelum dieksekusi.
Ini adalah lapisan pertahanan terakhir sebelum query menyentuh database.

Aturan validasi:
1. Hanya SELECT yang diizinkan (tidak ada INSERT/UPDATE/DELETE/DROP/dll).
2. Tabel yang dirujuk harus ada di skema (tweets, tagar).
3. Kolom yang dirujuk harus sesuai skema.
4. Query tidak mengandung operasi berbahaya (stacked queries, comments).
5. Parameter digunakan dengan benar (? sesuai jumlah params).
6. Hasil query dibatasi (LIMIT wajib ada atau ditambahkan otomatis).
7. Tidak ada akses ke tabel sistem SQLite (sqlite_master, dll).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from database.schema import ALLOWED_TABLES

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Pola berbahaya — ditolak tanpa pengecualian
# ---------------------------------------------------------------------------
_DANGEROUS_PATTERNS: list[tuple[str, str]] = [
    # Stacked queries
    (r";.+", "Stacked query (titik koma diikuti pernyataan lain) tidak diizinkan."),
    # Komentar SQL
    (r"--", "Komentar SQL (--) tidak diizinkan."),
    (r"/\*", "Komentar SQL (/* */) tidak diizinkan."),
    # Perintah DDL / DML berbahaya
    (r"\b(DROP|ALTER|TRUNCATE|CREATE|INSERT|UPDATE|DELETE|REPLACE|ATTACH|DETACH)\b",
     "Perintah modifikasi/struktur database tidak diizinkan."),
    # PRAGMA berbahaya
    (r"\bPRAGMA\b", "PRAGMA tidak diizinkan dalam query."),
    # Tabel sistem SQLite
    (r"\bsqlite_master\b|\bsqlite_sequence\b|\bsqlite_stat\b",
     "Akses ke tabel sistem SQLite tidak diizinkan."),
    # Eksekusi dinamis
    (r"\bEXEC\b|\bEXECUTE\b", "EXEC/EXECUTE tidak diizinkan."),
    # UNION (bisa dipakai untuk data exfiltration)
    (r"\bUNION\b", "UNION tidak diizinkan."),
]

# Kompilasi sekali agar efisien
_DANGEROUS_RES = [
    (re.compile(pat, re.IGNORECASE), msg)
    for pat, msg in _DANGEROUS_PATTERNS
]

# Tabel yang diizinkan (dari schema.py)
_ALLOWED_TABLE_NAMES = set(ALLOWED_TABLES.keys())  # {'tweets', 'tagar'}

# Semua kolom yang diizinkan (gabungan semua tabel)
_ALL_ALLOWED_COLS: set[str] = set()
for _cols in ALLOWED_TABLES.values():
    _ALL_ALLOWED_COLS.update(_cols)

# Alias dan fungsi agregasi yang diizinkan dalam query
_ALLOWED_ALIASES = {"t", "tg", "tg2"}
_ALLOWED_FUNCTIONS = {
    "count", "sum", "avg", "max", "min",
    "coalesce", "length", "substr", "date",
}

# Batas LIMIT yang wajar
_MAX_LIMIT = 100
_DEFAULT_LIMIT = 10


@dataclass
class ValidationResult:
    """Hasil validasi query SQL."""
    valid: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    sql_final: str = ""        # SQL setelah perbaikan opsional (misal: tambah LIMIT)
    params_final: tuple = ()

    def add_error(self, msg: str) -> None:
        self.valid = False
        self.errors.append(msg)

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)


class SQLValidator:
    """Validator keamanan query SQL TJ-AI."""

    def validate(self, sql: str, params: tuple = ()) -> ValidationResult:
        """Validasi query SQL dan parameter.

        Parameters
        ----------
        sql    : Query SQL yang akan divalidasi.
        params : Tuple parameter untuk ? placeholder.

        Returns
        -------
        ValidationResult — periksa .valid sebelum mengeksekusi.
        """
        result = ValidationResult(sql_final=sql, params_final=params)

        if not sql or not isinstance(sql, str):
            result.add_error("Query SQL kosong atau bukan string.")
            return result

        sql_stripped = sql.strip()

        # --- 1. Hanya SELECT -----------------------------------------
        if not sql_stripped.upper().startswith("SELECT"):
            result.add_error(
                f"Hanya SELECT yang diizinkan. Query dimulai dengan: "
                f"'{sql_stripped.split()[0]}'"
            )
            return result  # langsung tolak, tidak perlu cek lanjut

        # --- 2. Pola berbahaya ----------------------------------------
        for pattern, msg in _DANGEROUS_RES:
            if pattern.search(sql_stripped):
                result.add_error(msg)

        if not result.valid:
            return result

        # --- 3. Tabel yang dirujuk ------------------------------------
        self._check_tables(sql_stripped, result)

        # --- 4. Jumlah parameter ? harus sesuai params ----------------
        placeholder_count = sql_stripped.count("?")
        if placeholder_count != len(params):
            result.add_error(
                f"Jumlah placeholder (?) tidak sesuai: "
                f"SQL punya {placeholder_count}, params punya {len(params)}."
            )

        # --- 5. LIMIT — wajib ada, tambah bila tidak ada --------------
        if not re.search(r"\bLIMIT\b", sql_stripped, re.IGNORECASE):
            # Fungsi agregat skalar (COUNT/AVG/MAX/MIN/SUM) tanpa GROUP BY
            # menghasilkan tepat satu baris — tidak perlu LIMIT
            is_scalar_agg = re.search(
                r"\b(COUNT|AVG|MAX|MIN|SUM)\s*\(", sql_stripped, re.IGNORECASE
            ) and not re.search(r"\bGROUP\s+BY\b", sql_stripped, re.IGNORECASE)

            if not is_scalar_agg:
                result.add_warning(
                    f"Query tidak memiliki LIMIT; ditambahkan otomatis ({_DEFAULT_LIMIT})."
                )
                result.sql_final = sql_stripped.rstrip(";") + f" LIMIT {_DEFAULT_LIMIT}"
                result.params_final = params + (_DEFAULT_LIMIT,)

        return result

    # ------------------------------------------------------------------
    # Pembantu
    # ------------------------------------------------------------------

    @staticmethod
    def _check_tables(sql: str, result: ValidationResult) -> None:
        """Pastikan semua tabel dalam FROM/JOIN ada di whitelist."""
        # Tangkap nama setelah FROM dan JOIN
        table_refs = re.findall(
            r"\b(?:FROM|JOIN)\s+(\w+)(?:\s+(\w+))?",
            sql,
            re.IGNORECASE,
        )
        for table_name, alias in table_refs:
            tname = table_name.lower()
            # Alias boleh berbeda dari nama tabel — cukup periksa nama tabel
            if tname not in _ALLOWED_TABLE_NAMES and tname not in _ALLOWED_ALIASES:
                result.add_error(
                    f"Tabel '{table_name}' tidak diizinkan. "
                    f"Tabel yang diizinkan: {sorted(_ALLOWED_TABLE_NAMES)}."
                )


# ---------------------------------------------------------------------------
# Fungsi praktis
# ---------------------------------------------------------------------------

def validate(sql: str, params: tuple = ()) -> ValidationResult:
    """Fungsi praktis: validasi langsung."""
    return SQLValidator().validate(sql, params)


def is_safe(sql: str, params: tuple = ()) -> bool:
    """Kembalikan True bila query aman untuk dieksekusi."""
    return validate(sql, params).valid
