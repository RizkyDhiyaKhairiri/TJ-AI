"""Unit test Translator — Phase 12: Testing."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from nlp_engine.parser import parse
from nlp_engine.translator import translate, TranslateResult


def tr(question: str) -> TranslateResult:
    return translate(parse(question))


# ---------------------------------------------------------------------------
# Status & format dasar
# ---------------------------------------------------------------------------

def test_translate_ok_status():
    r = tr("Berapa jumlah tweet tentang TransJakarta?")
    assert r.status == "ok"
    assert r.sql.strip().upper().startswith("SELECT")


def test_translate_error_on_unknown():
    r = tr("cuaca hari ini bagaimana?")
    assert r.status == "error"


def test_no_string_concat_in_params():
    """Nilai pengguna harus ada di params, bukan dikoncatenasi ke SQL."""
    r = tr("Tampilkan 5 tweet negatif tentang TransJakarta")
    assert "negatif" not in r.sql
    assert "transjakarta" not in r.sql.lower()
    assert "negatif" in r.params
    assert any("transjakarta" in str(p).lower() for p in r.params)


# ---------------------------------------------------------------------------
# HITUNG
# ---------------------------------------------------------------------------

def test_hitung_count_star():
    r = tr("Berapa jumlah tweet?")
    assert "COUNT" in r.sql.upper()
    assert r.intent == "HITUNG"


def test_hitung_dengan_sentimen():
    r = tr("Berapa tweet negatif?")
    assert "sentimen" in r.sql.lower()
    assert "negatif" in r.params


def test_hitung_dengan_topik():
    # "TransJakarta" saja di-strip oleh parser (seluruh dataset tentang TJ),
    # sehingga query yang dihasilkan adalah COUNT tanpa WHERE.
    r = tr("Berapa tweet tentang TransJakarta?")
    assert r.intent == "HITUNG"
    assert "COUNT" in r.sql.upper()
    # Tidak ada LIKE karena topik transjakarta-only di-strip
    assert "LIKE" not in r.sql.upper()


def test_hitung_dengan_waktu_kemarin():
    r = tr("Hitung tweet negatif kemarin")
    assert "tanggal" in r.sql.lower()
    assert "negatif" in r.params


def test_hitung_or_sentimen():
    r = tr("berapa tweet positif atau netral?")
    assert "IN" in r.sql.upper()
    assert "positif" in r.params
    assert "netral" in r.params


# ---------------------------------------------------------------------------
# TAMPIL
# ---------------------------------------------------------------------------

def test_tampil_select_kolom():
    r = tr("Tampilkan 5 tweet terbaru")
    assert "tanggal" in r.sql.lower()
    assert "sentimen" in r.sql.lower()
    assert "LIMIT" in r.sql.upper()
    assert r.intent == "TAMPIL"


def test_tampil_limit_sesuai():
    r = tr("Tampilkan 7 tweet terbaru")
    assert 7 in r.params


def test_tampil_order_by_tanggal_desc():
    r = tr("Tampilkan 5 tweet terbaru")
    assert "ORDER BY tanggal DESC" in r.sql


def test_tampil_order_by_tanggal_asc():
    r = tr("Tampilkan 5 tweet terlama")
    assert "ORDER BY tanggal ASC" in r.sql


def test_tampil_order_by_like():
    r = tr("Tampilkan 5 tweet dengan like terbanyak")
    assert "ORDER BY jumlah_like DESC" in r.sql


def test_tampil_order_by_retweet():
    r = tr("Tampilkan 10 tweet dengan retweet terbanyak")
    assert "ORDER BY jumlah_retweet DESC" in r.sql


def test_tampil_not_negatif():
    r = tr("tampilkan tweet yang bukan keluhan")
    assert "!=" in r.sql or "NOT" in r.sql.upper()
    assert "negatif" in r.params


def test_tampil_angka_kata():
    r = tr("tampilkan lima tweet terlama tentang busway")
    assert 5 in r.params


def test_tampil_filter_waktu_minggu():
    r = tr("Tampilkan 10 tweet negatif minggu ini")
    assert ">=" in r.sql
    assert "<=" in r.sql


# ---------------------------------------------------------------------------
# TOP
# ---------------------------------------------------------------------------

def test_top_tagar_join():
    r = tr("tagar apa yang paling sering digunakan")
    assert "JOIN" in r.sql.upper()
    assert "GROUP BY" in r.sql.upper()
    assert r.intent == "TOP"


def test_top_akun_group_by():
    r = tr("akun mana yang paling sering membahas TransJakarta")
    assert "GROUP BY akun" in r.sql
    assert r.intent == "TOP"


# ---------------------------------------------------------------------------
# Parameter count
# ---------------------------------------------------------------------------

def test_param_count_hitung_sentimen():
    r = tr("berapa tweet negatif?")
    assert r.sql.count("?") == len(r.params)


def test_param_count_tampil_lengkap():
    r = tr("Tampilkan 5 tweet negatif tentang TransJakarta dengan like terbanyak")
    assert r.sql.count("?") == len(r.params)


def test_param_count_top():
    r = tr("tagar apa yang paling sering digunakan")
    assert r.sql.count("?") == len(r.params)
