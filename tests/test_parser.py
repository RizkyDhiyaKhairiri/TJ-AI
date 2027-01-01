"""Unit test Parser — Phase 12: Testing."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from nlp_engine.parser import parse, ParseResult


# ---------------------------------------------------------------------------
# Intent detection
# ---------------------------------------------------------------------------

def test_intent_hitung_berapa():
    r = parse("Berapa jumlah tweet tentang TransJakarta?")
    assert r.intent == "HITUNG"
    assert r.status == "ok"


def test_intent_hitung_total():
    r = parse("Berapa total tweet yang ada?")
    assert r.intent == "HITUNG"


def test_intent_tampil():
    r = parse("Tampilkan 5 tweet terbaru")
    assert r.intent == "TAMPIL"
    assert r.status == "ok"


def test_intent_top_tagar():
    r = parse("tagar apa yang paling sering digunakan")
    assert r.intent == "TOP"
    assert r.status == "ok"


def test_intent_top_akun():
    r = parse("akun mana yang paling sering membahas TransJakarta")
    assert r.intent == "TOP"
    assert r.kolom_top == "akun"


def test_intent_unknown():
    r = parse("cuaca hari ini bagaimana?")
    assert r.intent is None
    assert r.status == "unknown"
    assert len(r.pesan_klarifikasi) > 0


def test_intent_empty():
    r = parse("")
    assert r.intent is None
    assert r.status == "unknown"


# ---------------------------------------------------------------------------
# Slot: sentimen
# ---------------------------------------------------------------------------

def test_sentimen_negatif():
    r = parse("hitung tweet negatif")
    assert "negatif" in r.sentimen


def test_sentimen_positif():
    r = parse("hitung tweet positif")
    assert "positif" in r.sentimen


def test_sentimen_sinonim_keluhan():
    r = parse("tampilkan tweet keluhan")
    assert "negatif" in r.sentimen


def test_sentimen_sinonim_pujian():
    r = parse("tampilkan tweet pujian")
    assert "positif" in r.sentimen


def test_sentimen_or():
    r = parse("berapa tweet positif atau netral minggu ini")
    assert "positif" in r.sentimen
    assert "netral" in r.sentimen
    assert "OR" in r.logika


def test_sentimen_not():
    r = parse("tampilkan tweet yang bukan keluhan")
    assert "negatif" in r.sentimen
    assert "NOT" in r.logika


# ---------------------------------------------------------------------------
# Slot: batas & urutan
# ---------------------------------------------------------------------------

def test_batas_angka_digit():
    r = parse("Tampilkan 10 tweet terbaru")
    assert r.batas == 10


def test_batas_angka_kata():
    r = parse("tampilkan lima tweet terlama")
    assert r.batas == 5


def test_urutan_terbaru():
    r = parse("Tampilkan 5 tweet terbaru")
    assert r.urutan == "DESC_tanggal"


def test_urutan_terlama():
    r = parse("tampilkan 5 tweet terlama")
    assert r.urutan == "ASC_tanggal"


def test_urutan_like():
    r = parse("Tampilkan 5 tweet dengan like terbanyak")
    assert r.urutan == "DESC_jumlah_like"


def test_urutan_retweet():
    r = parse("Tampilkan 10 tweet dengan retweet terbanyak")
    assert r.urutan == "DESC_jumlah_retweet"


# ---------------------------------------------------------------------------
# Slot: waktu
# ---------------------------------------------------------------------------

def test_waktu_kemarin():
    r = parse("hitung tweet negatif kemarin")
    assert r.waktu.get("tipe") == "kemarin"
    assert r.waktu.get("mulai") != ""


def test_waktu_minggu_ini():
    r = parse("tampilkan 10 tweet negatif minggu ini")
    assert r.waktu.get("tipe") == "minggu_ini"


def test_waktu_bulan_ini():
    r = parse("berapa tweet positif bulan ini")
    assert r.waktu.get("tipe") == "bulan_ini"


# ---------------------------------------------------------------------------
# Slot: topik
# ---------------------------------------------------------------------------

def test_topik_transjakarta():
    # Ketika hanya ada "transjakarta" tanpa topik lain dan tanpa filter sentimen/waktu,
    # parser sengaja menghapus topik ini (seluruh dataset memang tentang TransJakarta,
    # filter LIKE %transjakarta% tidak mempersempit hasil).
    r = parse("berapa tweet tentang TransJakarta?")
    assert r.intent == "HITUNG"
    assert r.topik == []   # strip transjakarta — perilaku yang diharapkan


def test_topik_busway_normalisasi():
    r = parse("tampilkan lima tweet terlama tentang busway")
    assert "transjakarta" in r.topik


# ---------------------------------------------------------------------------
# HITUNG tidak punya urutan
# ---------------------------------------------------------------------------

def test_hitung_tanpa_urutan():
    r = parse("berapa tweet negatif kemarin")
    assert r.urutan is None
