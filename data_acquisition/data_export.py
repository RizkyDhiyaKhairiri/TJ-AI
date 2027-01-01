"""Ekspor data crawling — Phase 2: Data Acquisition.

Menyediakan fungsi untuk membaca, menggabungkan, dan mengekspor
file CSV hasil crawling dari datasets/raw/.

Cara pakai:
    from data_acquisition.data_export import load_raw, merge_raw, export_summary
    df = load_raw()          # baca semua CSV di datasets/raw/
    export_summary(df)       # cetak ringkasan ke layar
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from config.settings import DATASET_RAW_DIR, MINIMUM_TWEETS

logger = logging.getLogger(__name__)


def load_raw(directory: Path = DATASET_RAW_DIR) -> pd.DataFrame:
    """Baca semua file CSV di folder raw dan gabungkan menjadi satu DataFrame.

    Hanya membaca file *.csv (bukan *.meta.json).
    Mengembalikan DataFrame kosong bila tidak ada file.
    """
    csv_files = sorted(directory.glob("*.csv"))
    if not csv_files:
        logger.warning("Tidak ada file CSV di %s. Jalankan crawler lebih dulu.", directory)
        return pd.DataFrame()

    frames = []
    for f in csv_files:
        try:
            frames.append(pd.read_csv(f, encoding="utf-8"))
            logger.info("Dibaca: %s (%d baris)", f.name, frames[-1].shape[0])
        except Exception as exc:
            logger.error("Gagal membaca %s: %s", f.name, exc)

    if not frames:
        return pd.DataFrame()

    df = pd.concat(frames, ignore_index=True)
    # Hapus duplikat berdasarkan tweet_id bila kolom tersedia
    if "tweet_id" in df.columns:
        before = len(df)
        df = df.drop_duplicates(subset=["tweet_id"])
        removed = before - len(df)
        if removed:
            logger.info("Duplikat dihapus saat merge: %d baris", removed)

    logger.info("Total tweet setelah merge: %d", len(df))
    return df


def merge_raw(output_filename: str = "tweets_merged.csv") -> Path:
    """Gabungkan semua CSV raw menjadi satu file dan simpan di datasets/raw/.

    Returns
    -------
    Path ke file gabungan.
    """
    df = load_raw()
    if df.empty:
        raise ValueError("Tidak ada data raw untuk digabungkan.")

    output_path = DATASET_RAW_DIR / output_filename
    df.to_csv(output_path, index=False, encoding="utf-8")
    logger.info("File gabungan disimpan ke: %s", output_path)
    return output_path


def export_summary(df: pd.DataFrame | None = None) -> dict:
    """Cetak dan kembalikan ringkasan dataset raw.

    Parameters
    ----------
    df:
        DataFrame yang sudah dimuat. Bila None, load_raw() dipanggil
        otomatis.

    Returns
    -------
    dict berisi statistik ringkasan.
    """
    if df is None:
        df = load_raw()

    if df.empty:
        summary = {
            "jumlah_tweet": 0,
            "memenuhi_minimum": False,
            "minimum_wajib": MINIMUM_TWEETS,
            "pesan": "Belum ada data. Jalankan crawler lebih dulu.",
        }
        print(summary["pesan"])
        return summary

    keyword_dist: dict = {}
    if "keyword_sumber" in df.columns:
        keyword_dist = df["keyword_sumber"].value_counts().to_dict()

    tanggal_min = df["tanggal"].min() if "tanggal" in df.columns else "-"
    tanggal_max = df["tanggal"].max() if "tanggal" in df.columns else "-"

    memenuhi = len(df) >= MINIMUM_TWEETS

    summary = {
        "jumlah_tweet": len(df),
        "memenuhi_minimum": memenuhi,
        "minimum_wajib": MINIMUM_TWEETS,
        "tanggal_terlama": tanggal_min,
        "tanggal_terbaru": tanggal_max,
        "distribusi_keyword": keyword_dist,
        "kolom": list(df.columns),
    }

    print("=" * 50)
    print("RINGKASAN DATA CRAWLING TJ-AI")
    print("=" * 50)
    print(f"Jumlah tweet      : {summary['jumlah_tweet']}")
    print(f"Minimum wajib     : {MINIMUM_TWEETS}")
    status = "✅ TERPENUHI" if memenuhi else "❌ BELUM TERPENUHI"
    print(f"Status minimum    : {status}")
    print(f"Tanggal terlama   : {tanggal_min}")
    print(f"Tanggal terbaru   : {tanggal_max}")
    print("\nDistribusi per keyword:")
    for kw, cnt in keyword_dist.items():
        print(f"  {kw:<40} : {cnt}")
    print("=" * 50)

    return summary


def list_raw_files() -> list[dict]:
    """Kembalikan daftar file CSV raw beserta metadata-nya.

    Membaca file *.meta.json yang dihasilkan crawler.save() bila ada.
    """
    result = []
    for csv_file in sorted(DATASET_RAW_DIR.glob("*.csv")):
        entry: dict = {"file": csv_file.name, "path": str(csv_file)}
        meta_file = csv_file.with_suffix(".meta.json")
        if meta_file.exists():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
                entry.update(meta)
            except Exception:
                pass
        result.append(entry)
    return result
