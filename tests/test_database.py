"""Unit test Database — Phase 12: Testing."""

import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
import sqlite3

from database.schema import create_schema, table_exists, ALLOWED_TABLES
from database.connection import init_db, get_connection, get_db_info
from database.repository import (
    insert_tweet, insert_tagar, count_tweets,
    get_tweets, get_top_tagar, execute_query,
)
from config.settings import DATABASE_PATH


# ---------------------------------------------------------------------------
# Fixture: database sementara (tidak menyentuh tj_ai.db utama)
# ---------------------------------------------------------------------------

@pytest.fixture
def tmp_db(tmp_path):
    """Buat database SQLite sementara untuk setiap test."""
    db_path = tmp_path / "test_tj.db"
    # Init skema
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        create_schema(conn)
    return db_path


@pytest.fixture
def db_with_data(tmp_db):
    """Database sementara dengan 5 tweet seed."""
    sample = [
        {"tanggal": "2024-11-01", "akun": "u1", "teks": "transjakarta bagus", "jumlah_like": 10, "jumlah_retweet": 2, "jumlah_balasan": 1, "sentimen": "positif"},
        {"tanggal": "2024-11-02", "akun": "u2", "teks": "busway telat lagi", "jumlah_like": 20, "jumlah_retweet": 5, "jumlah_balasan": 3, "sentimen": "negatif"},
        {"tanggal": "2024-11-03", "akun": "u3", "teks": "transjakarta nyaman sekali", "jumlah_like": 15, "jumlah_retweet": 3, "jumlah_balasan": 2, "sentimen": "positif"},
        {"tanggal": "2024-11-04", "akun": "u4", "teks": "halte kotor", "jumlah_like": 5,  "jumlah_retweet": 1, "jumlah_balasan": 0, "sentimen": "negatif"},
        {"tanggal": "2024-11-05", "akun": "u5", "teks": "koridor 1 info jadwal", "jumlah_like": 3, "jumlah_retweet": 0, "jumlah_balasan": 1, "sentimen": "netral"},
    ]
    with sqlite3.connect(tmp_db) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        for t in sample:
            cur = conn.execute(
                "INSERT INTO tweets (tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen) VALUES (?,?,?,?,?,?,?)",
                (t["tanggal"], t["akun"], t["teks"], t["jumlah_like"], t["jumlah_retweet"], t["jumlah_balasan"], t["sentimen"]),
            )
            tid = cur.lastrowid
            # Tambah satu tagar per tweet
            conn.execute("INSERT INTO tagar (id_tweet, tagar) VALUES (?,?)", (tid, f"tag{tid}"))
    return tmp_db


# ---------------------------------------------------------------------------
# Skema
# ---------------------------------------------------------------------------

def test_tabel_tweets_ada(tmp_db):
    with sqlite3.connect(tmp_db) as conn:
        assert table_exists(conn, "tweets")


def test_tabel_tagar_ada(tmp_db):
    with sqlite3.connect(tmp_db) as conn:
        assert table_exists(conn, "tagar")


def test_allowed_tables_lengkap():
    assert "tweets" in ALLOWED_TABLES
    assert "tagar" in ALLOWED_TABLES
    assert "id" in ALLOWED_TABLES["tweets"]
    assert "sentimen" in ALLOWED_TABLES["tweets"]


# ---------------------------------------------------------------------------
# Foreign key
# ---------------------------------------------------------------------------

def test_foreign_key_aktif(tmp_db):
    """Insert tagar ke id_tweet yang tidak ada harus gagal."""
    with sqlite3.connect(tmp_db) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO tagar (id_tweet, tagar) VALUES (?, ?)", (9999, "test"))


# ---------------------------------------------------------------------------
# Insert & read
# ---------------------------------------------------------------------------

def test_insert_dan_baca(tmp_db):
    with sqlite3.connect(tmp_db) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        cur = conn.execute(
            "INSERT INTO tweets (tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen) VALUES (?,?,?,?,?,?,?)",
            ("2024-11-10", "user_test", "tweet uji coba", 1, 0, 0, "netral"),
        )
        tid = cur.lastrowid
        row = conn.execute("SELECT * FROM tweets WHERE id = ?", (tid,)).fetchone()
        assert row["teks"] == "tweet uji coba"
        assert row["sentimen"] == "netral"


def test_insert_tagar(tmp_db):
    with sqlite3.connect(tmp_db) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        cur = conn.execute(
            "INSERT INTO tweets (tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen) VALUES (?,?,?,?,?,?,?)",
            ("2024-11-10", "u", "tweet", 0, 0, 0, "netral"),
        )
        tid = cur.lastrowid
        conn.execute("INSERT INTO tagar (id_tweet, tagar) VALUES (?,?)", (tid, "transjakarta"))
        row = conn.execute("SELECT * FROM tagar WHERE id_tweet = ?", (tid,)).fetchone()
        assert row["tagar"] == "transjakarta"


# ---------------------------------------------------------------------------
# Database utama (tj_ai.db) — pastikan berisi data seed
# ---------------------------------------------------------------------------

def test_db_utama_ada():
    assert DATABASE_PATH.exists(), f"Database tidak ditemukan: {DATABASE_PATH}"


def test_db_utama_berisi_tweets():
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM tweets").fetchone()[0]
    assert count >= 30, f"Database harus berisi minimal 30 tweet, ada {count}"


def test_db_utama_berisi_tagar():
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM tagar").fetchone()[0]
    assert count > 0


def test_execute_query_select():
    rows = execute_query("SELECT COUNT(*) AS jumlah FROM tweets", ())
    assert isinstance(rows, list)
    assert rows[0]["jumlah"] >= 30


def test_execute_query_tolak_drop():
    with pytest.raises(ValueError, match="Hanya SELECT"):
        execute_query("DROP TABLE tweets", ())


def test_get_tweets_limit():
    rows = get_tweets(limit=3)
    assert len(rows) <= 3


def test_get_tweets_sentimen_filter():
    rows = get_tweets(sentimen="negatif", limit=100)
    for r in rows:
        assert r["sentimen"] == "negatif"


def test_count_tweets_total():
    total = count_tweets()
    assert total >= 30


def test_count_tweets_sentimen():
    neg = count_tweets(sentimen="negatif")
    pos = count_tweets(sentimen="positif")
    net = count_tweets(sentimen="netral")
    total = count_tweets()
    assert neg + pos + net == total


def test_get_top_tagar():
    top = get_top_tagar(limit=5)
    assert len(top) > 0
    assert "tagar" in top[0]
    assert "jumlah" in top[0]
    # Urutan descending
    if len(top) > 1:
        assert top[0]["jumlah"] >= top[1]["jumlah"]


def test_get_db_info():
    info = get_db_info()
    assert info["exists"] is True
    assert "tweets" in info["tables"]
    assert info["row_counts"]["tweets"] >= 30
