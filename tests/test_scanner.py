"""Unit test Scanner — Phase 12: Testing.

Menguji: tokenisasi, pengenalan TokenType, frasa multi-kata,
angka-dalam-kata, tagar/akun, normalisasi.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from nlp_engine.scanner import scan, ScanResult
from nlp_engine.tokenizer import TokenType


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def token_types(text: str) -> list[str]:
    return [t.type.name for t in scan(text).tokens]

def token_values(text: str) -> list[str]:
    return [t.normalized for t in scan(text).tokens]


# ---------------------------------------------------------------------------
# Test: input kosong / tidak valid
# ---------------------------------------------------------------------------

def test_empty_input():
    r = scan("")
    assert isinstance(r, ScanResult)
    assert r.tokens == []
    assert len(r.errors) > 0


def test_none_like_whitespace():
    r = scan("   ")
    assert r.tokens == []


# ---------------------------------------------------------------------------
# Test: TokenType dasar
# ---------------------------------------------------------------------------

def test_angka_digit():
    r = scan("5")
    assert r.tokens[0].type == TokenType.ANGKA
    assert r.tokens[0].normalized == "5"


def test_angka_dalam_kata():
    r = scan("tampilkan lima tweet")
    angka = [t for t in r.tokens if t.type == TokenType.ANGKA]
    assert len(angka) == 1
    assert angka[0].normalized == "5"


def test_intent_tampil():
    r = scan("Tampilkan tweet")
    intent = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_INTENT]
    assert intent[0].normalized == "TAMPIL"


def test_intent_hitung():
    r = scan("Berapa jumlah tweet")
    intents = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_INTENT]
    vals = [i.normalized for i in intents]
    assert "HITUNG" in vals


def test_filter_negatif():
    r = scan("tweet negatif")
    filters = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_FILTER]
    assert filters[0].normalized == "negatif"


def test_filter_sinonim_keluhan():
    r = scan("tweet keluhan")
    filters = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_FILTER]
    assert filters[0].normalized == "negatif"


def test_filter_sinonim_pujian():
    r = scan("tweet pujian")
    filters = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_FILTER]
    assert filters[0].normalized == "positif"


def test_logika_or():
    r = scan("positif atau negatif")
    logika = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_LOGIKA]
    assert logika[0].normalized == "OR"


def test_logika_not():
    r = scan("bukan keluhan")
    logika = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_LOGIKA]
    assert logika[0].normalized == "NOT"


def test_urutan_terbaru():
    r = scan("tweet terbaru")
    urutan = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_URUTAN]
    assert urutan[0].normalized == "DESC_tanggal"


def test_urutan_terlama():
    r = scan("tweet terlama")
    urutan = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_URUTAN]
    assert urutan[0].normalized == "ASC_tanggal"


def test_tanda_baca():
    r = scan("tweet?")
    punct = [t for t in r.tokens if t.type == TokenType.TANDA_BACA]
    assert len(punct) >= 1


# ---------------------------------------------------------------------------
# Test: frasa multi-kata
# ---------------------------------------------------------------------------

def test_frasa_like_terbanyak():
    r = scan("dengan like terbanyak")
    urutan = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_URUTAN]
    assert any("jumlah_like" in u.normalized for u in urutan)


def test_frasa_hari_ini():
    r = scan("hari ini")
    waktu = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_WAKTU]
    assert waktu[0].normalized == "hari_ini"


def test_frasa_minggu_ini():
    r = scan("minggu ini")
    waktu = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_WAKTU]
    assert waktu[0].normalized == "minggu_ini"


def test_frasa_bulan_ini():
    r = scan("bulan ini")
    waktu = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_WAKTU]
    assert waktu[0].normalized == "bulan_ini"


# ---------------------------------------------------------------------------
# Test: tagar & akun
# ---------------------------------------------------------------------------

def test_tagar_diekstrak():
    r = scan("tweet #TransJakarta hari ini")
    assert "transjakarta" in r.tagar


def test_akun_diekstrak():
    r = scan("tweet dari @tjfans")
    assert "tjfans" in r.akun


# ---------------------------------------------------------------------------
# Test: kalimat lengkap
# ---------------------------------------------------------------------------

def test_kalimat_lengkap_1():
    """'Tampilkan 5 tweet negatif tentang TransJakarta dengan like terbanyak'"""
    r = scan("Tampilkan 5 tweet negatif tentang TransJakarta dengan like terbanyak")
    types = token_types("Tampilkan 5 tweet negatif tentang TransJakarta dengan like terbanyak")
    assert "KATA_KUNCI_INTENT" in types
    assert "ANGKA" in types
    assert "KATA_KUNCI_FILTER" in types
    assert "KATA_KUNCI_URUTAN" in types


def test_kalimat_lengkap_2():
    """'berapa tweet positif atau netral minggu ini'"""
    r = scan("berapa tweet positif atau netral minggu ini")
    logika = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_LOGIKA]
    waktu  = [t for t in r.tokens if t.type == TokenType.KATA_KUNCI_WAKTU]
    assert logika[0].normalized == "OR"
    assert waktu[0].normalized == "minggu_ini"


def test_case_insensitive():
    r1 = scan("TAMPILKAN TWEET NEGATIF")
    r2 = scan("tampilkan tweet negatif")
    n1 = [t.normalized for t in r1.tokens]
    n2 = [t.normalized for t in r2.tokens]
    assert n1 == n2
