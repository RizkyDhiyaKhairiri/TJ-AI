"""Pipeline Data Processing — Phase 3.

Menggabungkan cleaning → normalization → deduplication → sentiment
menjadi satu alur yang dapat dipanggil dengan satu fungsi.

Cara pakai:
    from data_processing import run_pipeline
    df_processed = run_pipeline(df_raw)
"""

from __future__ import annotations

import logging

import pandas as pd

from data_processing.cleaning import clean_series
from data_processing.normalization import (
    normalize_text_series,
    normalize_date_series,
    extract_hashtags_series,
)
from data_processing.deduplication import deduplicate
from data_processing.sentiment import classify_series, sentiment_distribution

logger = logging.getLogger(__name__)


def run_pipeline(
    df: pd.DataFrame,
    use_near_dup: bool = False,
) -> pd.DataFrame:
    """Jalankan pipeline pemrosesan data lengkap.

    Input  : DataFrame raw dari crawler (kolom: tweet_id, tanggal, akun,
             teks, jumlah_like, jumlah_retweet, jumlah_balasan, ...)
    Output : DataFrame yang siap dimasukkan ke database SQLite.

    Kolom output wajib (sesuai skema dosen):
        id, tanggal, akun, teks, jumlah_like, jumlah_retweet,
        jumlah_balasan, sentimen

    Kolom tambahan (tidak disimpan ke tabel wajib, tapi berguna):
        teks_bersih, tagar_list
    """
    if df.empty:
        logger.warning("DataFrame masukan kosong; pipeline tidak dijalankan.")
        return df

    logger.info("Pipeline dimulai. Input: %d baris.", len(df))

    # --- 1. Cleaning ---------------------------------------------------------
    # Buat kolom teks_bersih dari teks mentah (tanpa mengubah kolom asli)
    if "teks" not in df.columns:
        logger.error("Kolom 'teks' tidak ditemukan. Pipeline dihentikan.")
        return df

    # Simpan teks asli untuk referensi (diperlukan ekstraksi tagar dari teks asli)
    teks_asli = df["teks"].copy()

    df["teks_bersih"] = clean_series(df["teks"], lowercase=True)
    logger.info("Cleaning selesai.")

    # --- 2. Normalisasi ------------------------------------------------------
    df["teks_bersih"] = normalize_text_series(df["teks_bersih"])
    if "tanggal" in df.columns:
        df["tanggal"] = normalize_date_series(df["tanggal"])
    logger.info("Normalisasi selesai.")

    # --- 3. Ekstraksi tagar (dari teks ASLI, sebelum tanda # dihapus) --------
    df["tagar_list"] = extract_hashtags_series(teks_asli)
    logger.info("Ekstraksi tagar selesai.")

    # --- 4. Hapus baris dengan teks kosong setelah cleaning ------------------
    before = len(df)
    df = df[df["teks_bersih"].str.strip().ne("")].reset_index(drop=True)
    removed_empty = before - len(df)
    if removed_empty:
        logger.info("Baris teks kosong dihapus: %d.", removed_empty)

    # --- 5. Deduplication ----------------------------------------------------
    df = deduplicate(df, use_near_dup=use_near_dup)
    logger.info("Deduplication selesai. Sisa: %d baris.", len(df))

    # --- 6. Klasifikasi sentimen ---------------------------------------------
    df["sentimen"] = classify_series(df["teks_bersih"])
    dist = sentiment_distribution(df["sentimen"])
    logger.info("Sentimen: positif=%d, negatif=%d, netral=%d", *dist.values())

    # --- 7. Siapkan kolom output sesuai skema wajib --------------------------
    # Kolom 'teks' di output berisi teks yang sudah dibersihkan
    df["teks"] = df["teks_bersih"]

    # Pastikan semua kolom wajib ada; isi 0 bila tidak ada
    for col in ("jumlah_like", "jumlah_retweet", "jumlah_balasan"):
        if col not in df.columns:
            df[col] = 0
        else:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    logger.info("Pipeline selesai. Output: %d baris.", len(df))
    return df
