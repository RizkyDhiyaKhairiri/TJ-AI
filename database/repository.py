"""Repository — Phase 4: SQLite Database.

Semua operasi database (INSERT, SELECT, COUNT) ada di sini.
Modul lain tidak boleh menulis SQL langsung — pakai fungsi dari sini.

Prinsip keamanan:
- Selalu gunakan parameterized query (? placeholder).
- Tidak ada string concatenation untuk nilai dari pengguna.
- Hanya operasi READ yang diekspos ke NLP engine (Phase 7-8).
"""

from __future__ import annotations

import logging
import sqlite3
from typing import Any

import pandas as pd

from database.connection import get_connection

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# INSERT
# ---------------------------------------------------------------------------

def insert_tweet(conn: sqlite3.Connection, tweet: dict) -> int:
    """Insert satu tweet; kembalikan id yang digenerate database.

    Parameters
    ----------
    tweet : dict dengan kunci:
        tanggal, akun, teks, jumlah_like, jumlah_retweet,
        jumlah_balasan, sentimen
    """
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO tweets (tanggal, akun, teks, jumlah_like,
                            jumlah_retweet, jumlah_balasan, sentimen)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            tweet.get("tanggal", ""),
            tweet.get("akun", ""),
            tweet.get("teks", ""),
            int(tweet.get("jumlah_like", 0)),
            int(tweet.get("jumlah_retweet", 0)),
            int(tweet.get("jumlah_balasan", 0)),
            tweet.get("sentimen", "netral"),
        ),
    )
    return cur.lastrowid


def insert_tagar(conn: sqlite3.Connection, id_tweet: int, tags: list[str]) -> None:
    """Insert banyak tagar untuk satu tweet sekaligus."""
    if not tags:
        return
    conn.executemany(
        "INSERT OR IGNORE INTO tagar (id_tweet, tagar) VALUES (?, ?)",
        [(id_tweet, tag.lower()) for tag in tags if tag.strip()],
    )


def insert_tweets_from_df(df: pd.DataFrame) -> int:
    """Insert seluruh DataFrame hasil pipeline ke database.

    Kolom wajib: tanggal, akun, teks, jumlah_like, jumlah_retweet,
                 jumlah_balasan, sentimen.
    Kolom opsional: tagar_list (list tagar per baris).

    Returns
    -------
    Jumlah tweet yang berhasil diinsert.
    """
    if df.empty:
        logger.warning("DataFrame kosong; tidak ada yang diinsert.")
        return 0

    inserted = 0
    skipped = 0
    with get_connection() as conn:
        for _, row in df.iterrows():
            tweet_id = insert_tweet(conn, row.to_dict())
            # INSERT OR IGNORE mengembalikan lastrowid=0 bila tweet sudah ada —
            # dalam kasus itu ambil id yang sudah ada agar tagar tidak di-insert ulang.
            is_new = bool(tweet_id)
            if not tweet_id:
                existing = conn.execute(
                    "SELECT id FROM tweets WHERE akun=? AND tanggal=? AND teks=?",
                    (row.get("akun", ""), row.get("tanggal", ""), row.get("teks", "")),
                ).fetchone()
                tweet_id = existing[0] if existing else None
            if tweet_id:
                tags = row.get("tagar_list", []) if hasattr(row, "get") else []
                if isinstance(tags, list):
                    insert_tagar(conn, tweet_id, tags)
            if is_new:
                inserted += 1
            else:
                skipped += 1

    if inserted:
        logger.info("Insert selesai: %d tweet baru, %d duplikat dilewati.", inserted, skipped)
    else:
        logger.info("Insert selesai: tidak ada tweet baru (%d duplikat dilewati).", skipped)
    return inserted


# ---------------------------------------------------------------------------
# SELECT — dipakai Translator (Phase 7) setelah validasi SQL
# ---------------------------------------------------------------------------

def execute_query(sql: str, params: tuple = ()) -> list[dict]:
    """Jalankan query SQL parameterized dan kembalikan list of dict.

    Hanya untuk query SELECT yang sudah divalidasi (Phase 8).
    Melempar ValueError bila SQL bukan SELECT.
    """
    sql_stripped = sql.strip().upper()
    if not sql_stripped.startswith("SELECT"):
        raise ValueError(f"Hanya SELECT yang diizinkan. Diterima: {sql[:40]!r}")

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def get_tweets(
    sentimen: str | None = None,
    limit: int = 10,
    order_by: str = "tanggal",
    desc: bool = True,
) -> list[dict]:
    """Ambil tweet dengan filter opsional.

    Parameters
    ----------
    sentimen : 'positif' | 'negatif' | 'netral' | None (semua)
    limit    : jumlah maksimum baris
    order_by : kolom untuk urutan ('tanggal', 'jumlah_like', dll.)
    desc     : True = descending
    """
    # Kolom order_by divalidasi whitelist agar aman
    allowed_order = {"tanggal", "jumlah_like", "jumlah_retweet", "jumlah_balasan", "id"}
    if order_by not in allowed_order:
        order_by = "tanggal"

    direction = "DESC" if desc else "ASC"
    params: list[Any] = []

    where = ""
    if sentimen:
        where = "WHERE sentimen = ?"
        params.append(sentimen)

    sql = f"""
        SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet,
               jumlah_balasan, sentimen
        FROM tweets
        {where}
        ORDER BY {order_by} {direction}
        LIMIT ?
    """
    params.append(limit)

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def count_tweets(
    keyword: str | None = None,
    sentimen: str | None = None,
    tanggal_mulai: str | None = None,
    tanggal_selesai: str | None = None,
) -> int:
    """Hitung jumlah tweet sesuai filter."""
    conditions: list[str] = []
    params: list[Any] = []

    if keyword:
        conditions.append("teks LIKE ?")
        params.append(f"%{keyword}%")
    if sentimen:
        conditions.append("sentimen = ?")
        params.append(sentimen)
    if tanggal_mulai:
        conditions.append("tanggal >= ?")
        params.append(tanggal_mulai)
    if tanggal_selesai:
        conditions.append("tanggal <= ?")
        params.append(tanggal_selesai)

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    sql = f"SELECT COUNT(*) FROM tweets {where}"

    with get_connection() as conn:
        return conn.execute(sql, params).fetchone()[0]


def get_top_tagar(limit: int = 10) -> list[dict]:
    """Kembalikan tagar yang paling sering muncul."""
    sql = """
        SELECT tagar, COUNT(*) AS jumlah
        FROM tagar
        GROUP BY tagar
        ORDER BY jumlah DESC
        LIMIT ?
    """
    with get_connection() as conn:
        rows = conn.execute(sql, (limit,)).fetchall()
        return [dict(r) for r in rows]


def get_top_akun(limit: int = 10) -> list[dict]:
    """Kembalikan akun yang paling sering muncul dalam tweet."""
    sql = """
        SELECT akun, COUNT(*) AS jumlah_tweet
        FROM tweets
        GROUP BY akun
        ORDER BY jumlah_tweet DESC
        LIMIT ?
    """
    with get_connection() as conn:
        rows = conn.execute(sql, (limit,)).fetchall()
        return [dict(r) for r in rows]
