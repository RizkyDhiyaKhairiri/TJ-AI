"""Koneksi SQLite — Phase 4: SQLite Database.

Menyediakan satu titik masuk untuk membuka koneksi ke tj_ai.db.
Semua modul lain meminta koneksi dari sini, tidak membuat sendiri.

Fitur:
- Foreign key diaktifkan otomatis (PRAGMA foreign_keys = ON).
- Row factory diset ke sqlite3.Row agar kolom bisa diakses by name.
- Koneksi bisa dipakai sebagai context manager (with get_connection()).
"""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from config.settings import DATABASE_PATH
from database.schema import create_schema

logger = logging.getLogger(__name__)


def _configure(conn: sqlite3.Connection) -> None:
    """Konfigurasi awal setiap koneksi baru."""
    # Aktifkan foreign key — wajib tiap koneksi di SQLite
    conn.execute("PRAGMA foreign_keys = ON")
    # Akses kolom hasil query by name: row["tanggal"]
    conn.row_factory = sqlite3.Row
    # WAL mode: pembacaan tidak memblokir penulisan
    conn.execute("PRAGMA journal_mode = WAL")


def init_db(db_path: Path = DATABASE_PATH) -> None:
    """Buat database dan skema jika belum ada.

    Dipanggil sekali saat aplikasi pertama dijalankan.
    Aman untuk dipanggil berulang kali (IF NOT EXISTS).
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        _configure(conn)
        create_schema(conn)
    logger.info("Database diinisialisasi: %s", db_path)


@contextmanager
def get_connection(
    db_path: Path = DATABASE_PATH,
) -> Generator[sqlite3.Connection, None, None]:
    """Context manager yang membuka dan menutup koneksi SQLite.

    Contoh:
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM tweets LIMIT 5").fetchall()

    Transaksi di-commit otomatis jika tidak ada exception;
    di-rollback jika ada exception.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    _configure(conn)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_db_info(db_path: Path = DATABASE_PATH) -> dict:
    """Kembalikan informasi ringkas database (untuk debugging/demo)."""
    if not db_path.exists():
        return {"exists": False, "path": str(db_path)}

    with get_connection(db_path) as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        table_names = [t["name"] for t in tables]

        counts = {}
        for t in table_names:
            counts[t] = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]

        size_bytes = db_path.stat().st_size

    return {
        "exists": True,
        "path": str(db_path),
        "size_kb": round(size_bytes / 1024, 2),
        "tables": table_names,
        "row_counts": counts,
    }
