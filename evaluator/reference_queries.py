"""SQL Acuan — Phase 10: Evaluator.

SQL acuan adalah query yang ditulis manual oleh pengembang
sebagai "ground truth" untuk membandingkan hasil Translator.

Perbandingan dilakukan pada HASIL EKSEKUSI (bukan teks SQL),
sesuai spesifikasi UAS: akurasi = jumlah hasil benar / 30 × 100%.

Format:
  id      : sesuai test_questions.py
  sql     : query SQL acuan (parameterized)
  params  : tuple parameter

Catatan waktu:
  Soal yang bergantung tanggal (kemarin, minggu ini, bulan ini)
  menggunakan fungsi Python datetime agar cocok saat dijalankan.
"""

from __future__ import annotations

from datetime import date, timedelta


def _today() -> str:
    return date.today().isoformat()

def _kemarin() -> str:
    return (date.today() - timedelta(days=1)).isoformat()

def _minggu_ini_mulai() -> str:
    today = date.today()
    return (today - timedelta(days=today.weekday())).isoformat()

def _bulan_ini_mulai() -> str:
    return date.today().replace(day=1).isoformat()


def get_reference_queries() -> dict[str, dict]:
    """Kembalikan dict id → {sql, params} untuk semua 30 soal."""
    today     = _today()
    kemarin   = _kemarin()
    ming_mul  = _minggu_ini_mulai()
    bln_mul   = _bulan_ini_mulai()

    return {
        # ---- DASAR ----
        "D01": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets",
            "params": (),
        },
        "D02": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets ORDER BY tanggal DESC LIMIT ?",
            "params": (5,),
        },
        "D03": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets ORDER BY tanggal ASC LIMIT ?",
            "params": (5,),
        },
        "D04": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets ORDER BY jumlah_like DESC LIMIT ?",
            "params": (5,),
        },
        "D05": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE sentimen = ?",
            "params": ("negatif",),
        },
        "D06": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE sentimen = ?",
            "params": ("positif",),
        },
        "D07": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE sentimen = ? LIMIT ?",
            "params": ("negatif", 5),
        },
        "D08": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE teks LIKE ?",
            "params": ("%telat%",),
        },
        "D09": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets ORDER BY jumlah_retweet DESC LIMIT ?",
            "params": (10,),
        },
        "D10": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets",
            "params": (),
        },
        # ---- MENENGAH ----
        "M01": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE teks LIKE ? AND sentimen = ?",
            "params": ("%transjakarta%", "negatif"),
        },
        "M02": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE teks LIKE ? AND sentimen = ? ORDER BY jumlah_like DESC LIMIT ?",
            "params": ("%transjakarta%", "negatif", 5),
        },
        "M03": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE sentimen = ? AND tanggal = ?",
            "params": ("negatif", kemarin),
        },
        "M04": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE sentimen = ? AND tanggal >= ? AND tanggal <= ? LIMIT ?",
            "params": ("negatif", ming_mul, today, 10),
        },
        "M05": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE sentimen = ? AND tanggal >= ? AND tanggal <= ?",
            "params": ("positif", bln_mul, today),
        },
        "M06": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE sentimen = ? ORDER BY tanggal DESC LIMIT ?",
            "params": ("negatif", 5),
        },
        "M07": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE sentimen = ? ORDER BY jumlah_like DESC LIMIT ?",
            "params": ("positif", 5),
        },
        "M08": {
            "sql":    "SELECT tg.tagar, COUNT(*) AS jumlah FROM tagar tg JOIN tweets t ON tg.id_tweet = t.id GROUP BY tg.tagar ORDER BY jumlah DESC LIMIT ?",
            "params": (10,),
        },
        "M09": {
            "sql":    "SELECT akun, COUNT(*) AS jumlah_tweet FROM tweets WHERE teks LIKE ? GROUP BY akun ORDER BY jumlah_tweet DESC LIMIT ?",
            "params": ("%transjakarta%", 10),
        },
        "M10": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE teks LIKE ?",
            "params": ("%gangguan%",),
        },
        "M11": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE teks LIKE ? LIMIT ?",
            "params": ("%halte%", 5),
        },
        "M12": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE sentimen = ? AND tanggal >= ? AND tanggal <= ?",
            "params": ("netral", ming_mul, today),
        },
        "M13": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE teks LIKE ? LIMIT ?",
            "params": ("%penuh%", 5),
        },
        "M14": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE teks LIKE ? AND sentimen = ?",
            "params": ("%transjakarta%", "positif"),
        },
        # ---- LANJUT ----
        "L01": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE sentimen IN (?, ?) AND tanggal >= ? AND tanggal <= ?",
            "params": ("positif", "netral", ming_mul, today),
        },
        "L02": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE sentimen != ? LIMIT ?",
            "params": ("negatif", 10),
        },
        "L03": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE teks LIKE ? ORDER BY tanggal ASC LIMIT ?",
            "params": ("%transjakarta%", 5),
        },
        "L04": {
            "sql":    "SELECT COUNT(*) AS jumlah FROM tweets WHERE sentimen IN (?, ?)",
            "params": ("positif", "negatif"),
        },
        "L05": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE sentimen != ? ORDER BY tanggal DESC LIMIT ?",
            "params": ("positif", 10),
        },
        "L06": {
            "sql":    "SELECT id, tanggal, akun, teks, jumlah_like, jumlah_retweet, jumlah_balasan, sentimen FROM tweets WHERE teks LIKE ? AND sentimen = ? ORDER BY tanggal ASC LIMIT ?",
            "params": ("%transjakarta%", "negatif", 3),
        },
        # ---- GRUP ----
        "G01": {
            "sql":    "SELECT sentimen, COUNT(*) AS jumlah FROM tweets GROUP BY sentimen ORDER BY jumlah DESC LIMIT ?",
            "params": (10,),
        },
        "G02": {
            "sql":    "SELECT tanggal, COUNT(*) AS jumlah FROM tweets GROUP BY tanggal ORDER BY jumlah DESC LIMIT ?",
            "params": (10,),
        },
        "G03": {
            "sql":    "SELECT akun, COUNT(*) AS jumlah FROM tweets GROUP BY akun ORDER BY jumlah DESC LIMIT ?",
            "params": (10,),
        },
    }
