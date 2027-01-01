"""Skema database SQLite — Phase 4: SQLite Database.

Mendefinisikan tabel wajib dari dosen:
  - tweets : data tweet hasil crawling + sentimen
  - tagar  : tagar yang diekstrak dari setiap tweet

Struktur ini TIDAK boleh diubah tanpa alasan jelas (ketentuan UAS).
Pengembangan tambahan didokumentasikan di sini.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# DDL — persis sesuai ketentuan dosen
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
-- Tabel utama: tweet hasil crawling X tentang TransJakarta
CREATE TABLE IF NOT EXISTS tweets (
    id INTEGER PRIMARY KEY,
    tanggal TEXT,
    akun TEXT,
    teks TEXT,
    jumlah_like INTEGER DEFAULT 0,
    jumlah_retweet INTEGER DEFAULT 0,
    jumlah_balasan INTEGER DEFAULT 0,
    sentimen TEXT
);

-- Tabel tagar: hasil ekstraksi tagar dari teks tweet
CREATE TABLE IF NOT EXISTS tagar (
    id_tweet INTEGER,
    tagar TEXT,
    FOREIGN KEY (id_tweet) REFERENCES tweets(id)
);

-- Index untuk mempercepat query filter/urutan yang sering dipakai
CREATE INDEX IF NOT EXISTS idx_tweets_tanggal   ON tweets(tanggal);
CREATE INDEX IF NOT EXISTS idx_tweets_sentimen  ON tweets(sentimen);
CREATE INDEX IF NOT EXISTS idx_tweets_like      ON tweets(jumlah_like);
CREATE INDEX IF NOT EXISTS idx_tagar_id_tweet   ON tagar(id_tweet);
CREATE INDEX IF NOT EXISTS idx_tagar_tagar      ON tagar(tagar);

-- Unique index untuk mencegah duplikat tweet saat crawling ulang
CREATE UNIQUE INDEX IF NOT EXISTS idx_tweets_unique ON tweets(akun, tanggal, teks);

-- Unique index untuk mencegah duplikat tagar pada tweet yang sama
CREATE UNIQUE INDEX IF NOT EXISTS idx_tagar_unique ON tagar(id_tweet, tagar);
"""

# Nama tabel & kolom yang diizinkan — dipakai SQL Validator (Phase 8)
ALLOWED_TABLES = {"tweets": {"id", "tanggal", "akun", "teks", "jumlah_like",
                             "jumlah_retweet", "jumlah_balasan", "sentimen"},
                  "tagar": {"id_tweet", "tagar"}}


def create_schema(conn) -> None:
    """Buat semua tabel dan index pada koneksi SQLite.

    FOREIGN KEY SQLite harus diaktifkan per-koneksi
    (lihat database/connection.py).
    """
    conn.executescript(SCHEMA_SQL)
    logger.info("Skema database dibuat/diverifikasi.")


def table_exists(conn, table: str) -> bool:
    """Cek apakah sebuah tabel sudah ada di database."""
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row is not None


def table_row_counts(conn) -> dict[str, int]:
    """Kembalikan jumlah baris setiap tabel (untuk verifikasi demo)."""
    counts = {}
    for table in ("tweets", "tagar"):
        if table_exists(conn, table):
            counts[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        else:
            counts[table] = 0
    return counts
