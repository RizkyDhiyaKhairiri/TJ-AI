"""Pipeline inferensi lengkap — Phase 11.

Satu fungsi: pertanyaan pengguna → jawaban bahasa Indonesia.

Alur:
    Scanner → Parser → Translator → SQL Validator → SQLite
    → Response Generator → teks jawaban.

Modul ini tidak mengimport streamlit — bisa dipakai dari CLI/evaluator juga.
"""

from __future__ import annotations

import logging

from database.connection import init_db
from database.repository import execute_query
from nlp_engine.parser import parse
from nlp_engine.translator import translate
from nlp_engine.sql_validator import validate
from nlp_engine.response_generator import generate

logger = logging.getLogger(__name__)

_initialized = False


def _ensure_db() -> None:
    """Pastikan database + skema siap (sekali per proses)."""
    global _initialized
    if not _initialized:
        init_db()
        _initialized = True


def answer_question(question: str) -> tuple[str, dict]:
    """Jawab satu pertanyaan pengguna.

    Parameters
    ----------
    question : teks pertanyaan bahasa Indonesia.

    Returns
    -------
    (jawaban_markdown, metadata)
    metadata berisi intent, sql, params, jumlah_baris, status.
    """
    _ensure_db()

    # 1. Parser (Scanner berjalan di dalamnya)
    pr = parse(question)

    # 2. Translator
    tr = translate(pr)

    # 3. Validator
    vr = validate(tr.sql, tr.params)

    # 4. Eksekusi hanya bila valid
    rows: list[dict] = []
    if vr.valid:
        try:
            rows = execute_query(vr.sql_final, vr.params_final)
        except Exception as exc:
            logger.exception("Eksekusi query gagal: %s", exc)
            return (
                "Terjadi kesalahan saat mengambil data. Silakan coba lagi.",
                {"status": "db_error", "error": str(exc)},
            )
    else:
        logger.warning("Query ditolak validator: %s", vr.errors)

    # 5. Response Generator
    resp = generate(pr, tr, rows)

    metadata = {
        "status":   "error" if resp.is_error else "ok",
        "intent":   resp.intent,
        "sql":      vr.sql_final,
        "params":   vr.params_final,
        "rows":     resp.jumlah_baris,
        "is_empty": resp.is_empty,
        "validation_errors": vr.errors,
    }
    return resp.text, metadata
